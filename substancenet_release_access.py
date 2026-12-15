"""Read a selected public master build from a locally verified, immutable release.

The caller supplies the trusted parent manifest and the release-relative master
index name. No workspace registry, original input, or network fallback is read.
Do not use a release directory that another process can modify during access.
"""

import hashlib
import json
from pathlib import Path

from substancenet_master_data import (
    MasterDataError, MasterInterface, SCHEMA_VERSION, _file_digest, _SHA256_PATTERN,
)


def _relative(name):
    if (not isinstance(name, str) or not name or any(c in name for c in '\\:\x00')
            or any(part in ('', '.', '..') for part in name.split('/'))):
        raise MasterDataError('Expected a canonical release-relative path')
    return Path(name)


def _project(mapping, keys):
    return {key: mapping[key] for key in keys.split() if key in mapping}


_FIELD = 'field_id master_column native_name native_position native_path'


class _SelectedTable(MasterInterface):
    """Reuse the native scanner and ordinal tracing without workspace lookup."""

    def __init__(self, root, table):
        self.root = root
        self.table = table
        self._namespace_tables = {table['record_identity']['namespace']: table['master_table_id']}

    def _table(self, table_id):
        if table_id != self.table['master_table_id']:
            raise MasterDataError('Table is not the selected release table')
        return self.table


class ReleaseMasterInterface:
    """Exact-ID release access. Membership in the pinned inventory is mandatory."""

    def __init__(self, parent_manifest, *, master_index):
        parent_manifest = Path(parent_manifest).absolute()
        self._root = parent_manifest.parent.resolve()
        parent = json.loads(self._path(parent_manifest.name).read_text(encoding='utf-8'))
        pin = parent['components']['master']
        inventory = self._json(pin['path'], pin['sha256'])
        for key in ('snapshot_id', 'master_build_id'):
            if not inventory.get(key) or (key in parent and parent[key] != inventory[key]):
                raise MasterDataError('Release master inventory identity disagrees with parent')
        self._members = {}
        for item in inventory['files']:
            name = _relative(item['path']).as_posix()
            if (name in self._members or not _SHA256_PATTERN.fullmatch(item['sha256'])
                    or type(item['size_bytes']) is not int or item['size_bytes'] < 0):
                raise MasterDataError('Invalid or duplicate master inventory member')
            self._members[name] = (item['sha256'], item['size_bytes'])
        index_name = _relative(master_index)
        index = self._member_json(index_name.as_posix())
        if index.get('schema_version') != SCHEMA_VERSION:
            raise MasterDataError('Unsupported master schema version')
        for key in ('snapshot_id', 'master_build_id'):
            if key in index and index[key] != inventory[key]:
                raise MasterDataError('Master index identity disagrees with inventory')
        self._base = index_name.parent
        self._entries = {entry['master_table_id']: entry for entry in index['tables']}
        if len(self._entries) != len(index['tables']):
            raise MasterDataError('Duplicate release master table ID')

    def _path(self, name):
        path = self._root / _relative(name)
        # Reject symlinks (including in-root aliases) before reading members.
        if path.resolve() != path or not path.is_file():
            raise MasterDataError('Release member is not a regular in-place file')
        return path

    def _json(self, name, digest, size=None):
        path = self._path(name)
        if size is not None and path.stat().st_size != size:
            raise MasterDataError('Release member size mismatch')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise MasterDataError('Release member digest mismatch')
        return json.loads(data)

    def _member(self, name):
        if name not in self._members:
            raise MasterDataError('File is not in the pinned master inventory')
        return self._members[name]

    def _member_json(self, name, expected_digest=None):
        digest, size = self._member(name)
        if expected_digest is not None and digest != expected_digest:
            raise MasterDataError('Index and inventory disagree on table digest')
        return self._json(name, digest, size)

    def _select(self, master_table_id, build_fingerprint, *, verify_data=False):
        entry = self._entries.get(master_table_id)
        if entry is None or entry['build_fingerprint'] != build_fingerprint:
            raise MasterDataError('Use the exact release master_table_id and build_fingerprint')
        name = (self._base / _relative(entry['manifest'])).as_posix()
        expected = entry['manifest_sha256']
        if not isinstance(expected, str) or not _SHA256_PATTERN.fullmatch(expected):
            raise MasterDataError('Invalid table digest in release index')
        table = self._member_json(name, expected)
        if (table['master_table_id'] != master_table_id or table['build_fingerprint'] != build_fingerprint
                or table['record_identity']['namespace'] != entry['record_namespace']):
            raise MasterDataError('Release table identity disagrees with index')
        for part in table['data_files']:
            if 'external_path' in part:
                raise MasterDataError('External data files are not release members')
            name = (self._base / _relative(part.get('relative_path'))).as_posix()
            digest, size = self._member(name)
            if digest != part['sha256'] or size != part['size']:
                raise MasterDataError('Table data identity disagrees with inventory')
            path = self._path(name)
            if path.stat().st_size != size or (verify_data and _file_digest(path) != digest):
                raise MasterDataError('Release Parquet does not match inventory')
            part.pop('materialization_stat', None)
        return _SelectedTable(self._root / self._base, table)

    def list_tables(self):
        """List exact IDs and fingerprints from the pinned release index only."""
        return [_project(entry, 'master_table_id build_fingerprint') for entry in self._entries.values()]

    def describe_table(self, master_table_id, build_fingerprint):
        table = self._select(master_table_id, build_fingerprint).table
        result = _project(table, 'master_table_id build_fingerprint row_count field_count state disposition lineage_level lineage_gaps package_mapping_gaps')
        result['fields'] = [_project(field, _FIELD) for field in table['descriptor']['fields']]
        return result

    def scan(self, master_table_id, build_fingerprint, *, columns=None, filters=None,
             batch_size=32768, include_record_id=True):
        selected = self._select(master_table_id, build_fingerprint, verify_data=True)
        return selected.scan(master_table_id, columns=columns, filters=filters,
                             batch_size=batch_size, include_record_id=include_record_id)

    def trace(self, master_table_id, build_fingerprint, record_id, field):
        selected = self._select(master_table_id, build_fingerprint)
        raw = selected.trace(record_id, field)
        result = _project(raw, 'master_record_id master_table_id source_row source_occurrence_id lineage_level lineage_gaps package_mapping_gaps contributing_raw_rows_materialized')
        result['build_fingerprint'] = build_fingerprint
        result['field'] = _project(raw['field'], _FIELD)
        result['artifact'] = _project(raw['artifact'], 'artifact_id package_id member_path sha256 identity_basis')
        selector = raw['native_selector']
        result['native_selector'] = _project(selector, 'convention native_record_ordinal native_field_position native_field_name native_field_path worksheet_member')
        result['native_selector']['native_table'] = _project(selector['native_table'], 'kind table_id sheet_name sheet_index member_path')
        result['native_selector']['reader'] = _project(selector['reader'], 'format encoding delimiter quotechar escapechar doublequote header_records zip_member tar_member sheet first_row character_widths json_path positional_string_arrays input_compression')
        return result
