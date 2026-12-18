"""Original-task outcomes from the canonical journal and reconciliation inventory."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path

from .retained import FROZEN_REVISION, readonly

CANONICAL_JOB = "family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'"
_RECONCILIATION = 'output-reconciliation.jsonl'
_POPULATION = 'population-row02-json-reference-evidence.jsonl'
_EVICTION = 'eviction-request-reference-evidence.jsonl'
# Match the pinned cohort and emitted receipt in the repository's
# substancenet_master_reconcile._fhwa_hash_references. A filename or a general
# row-59 classification is not a binding to this specific retained member.
_FHWA = 'fhwa-row59-input-hash-reference-evidence.jsonl'
_FHWA_SHA256 = '935c3d2bb8e824b111f86e07da034d4dd64bd3c495b7daf5aed8cbae65af0a7d'
_FHWA_COUNT = 70
_SUPPORTED = {(2, 'non_data_reference'), (59, 'non_data_reference'),
              (45, 'request_metadata_reference'),
              (45, 'variable_dictionary_reference')}


def _stamp(stat):
    return stat.st_dev, stat.st_ino, stat.st_mtime_ns, stat.st_size


def _payload(text):
    try:
        value = json.loads(text)
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


class OriginalReferences:
    """Verify supported reference receipts, without classifying source data.

    The controller trusts the retained canonical reconciliation, not a report,
    catalog role, absent output or private pilot. Each supported receipt shape
    has a matching census and source-specific binding check.
    """

    def __init__(self, work):
        self.work = Path(work)
        self.catalog = self.work/'inputs/catalog.sqlite3'
        self._cache = {}

    def _index(self, name, identify, keep):
        path = self.work/name
        try:
            stamp = _stamp(path.stat())
            cached = self._cache.get(name)
            if cached and cached[0] == stamp:
                return cached[1]
            counts, entries = Counter(), {}
            with path.open(encoding='utf8') as stream:
                stamp = _stamp(os.fstat(stream.fileno()))
                for line in stream:
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        return {}
                    identity = identify(row)
                    if isinstance(identity, str) and identity:
                        counts[identity] += 1
                        if keep(row):
                            entries[identity] = row
                if stamp != _stamp(os.fstat(stream.fileno())):
                    return {}
        except (FileNotFoundError, UnicodeError, json.JSONDecodeError):
            return {}
        # Even a conflicting non-reference receipt makes the reference ambiguous.
        unique = {k: r for k, r in entries.items() if counts[k] == 1}
        self._cache[name] = stamp, unique
        return unique

    @staticmethod
    def _table(db, identity):
        rows = db.execute("""SELECT source_row,asset_id,schema_id,payload FROM records
                             WHERE catalog='tables' AND identity=? LIMIT 2""", (identity,)).fetchall()
        return rows[0] if len(rows) == 1 and all(rows[0][:3]) else None

    def _fhwa_bindings(self):
        try:
            raw = (self.work/_FHWA).read_bytes()
            if hashlib.sha256(raw).hexdigest() != _FHWA_SHA256:
                return {}
            inventory = _payload((self.work/'inputs/input_inventory.json').read_text(encoding='utf8'))
            if inventory.get('evidence_revision') != FROZEN_REVISION:
                return {}
            items = {}
            for line in raw.splitlines():
                item = _payload(line)
                identity = item.get('table_id')
                if not isinstance(identity, str) or not identity or identity in items:
                    return {}
                items[identity] = item
            return items if len(items) == _FHWA_COUNT else {}
        except (FileNotFoundError, UnicodeError):
            return {}

    def _fhwa_matches(self, db, row, table, item):
        source, asset, schema, payload = table
        member = 'input-hashes.json'
        if (not item or item.get('archive_member') != member or item.get('asset_id') != asset
                or item.get('schema_id') != schema
                or row != dict(item, source_row=59, state='non_data_reference',
                               reference_kind='transformation_input_receipt', selector=member,
                               revision=FROZEN_REVISION, binding_evidence=_FHWA, release_ready=False,
                               release_disposition='private_review', owner_ruling='Q-022',
                               reason='Historical FHWA derivative input-page checksum inventory, not observations')):
            return False
        sibling = item['observation_table_id']
        observation = self._table(db, sibling) if sibling != row['table_id'] else None
        archives = db.execute("""SELECT payload FROM records
            WHERE catalog='assets' AND identity=? AND source_row=59 LIMIT 2""", (asset,)).fetchall()
        if observation is None or observation[:2] != (source, asset) or len(archives) != 1:
            return False
        native, archive, obs = map(_payload, (payload, archives[0][0], observation[3]))
        path = item['evidence']
        return (native.get('archive_member') == native.get('name') == member
                and native.get('format') == 'zip' and native.get('evidence') == [path]
                and native.get('row_count') == 1
                and native.get('member_uncompressed_size_bytes') == item['member_size_bytes']
                and archive.get('format') == 'zip' and archive.get('evidence_reference') == path
                and archive.get('sha256') == item['archive_sha256']
                and archive.get('size_bytes') == item['archive_size_bytes']
                and obs.get('format') == 'zip' and obs.get('evidence') == [path]
                and obs.get('archive_member') == 'native-segments.csv')

    def cms_pos_sidecars(self, ids):
        """Verify only reviewed historical POS sidecars, not general row-29 JSON.

        Keep this verifier separate from worklist discovery. Reproduce the
        canonical reconciliation's frozen table/asset binding, then require its
        exact private receipt (a catalog classification alone proves nothing).
        """
        if not ids or not self.catalog.is_file():
            return {}
        index = self._index(_RECONCILIATION, lambda r: r.get('table_id'),
                            lambda r: r.get('source_row') == 29 and r.get('state') == 'non_data_reference')
        accepted = {}
        with readonly(self.catalog) as db:
            db.execute('BEGIN')
            for identity in sorted(set(ids).intersection(index)):
                table = self._table(db, identity)
                if not table or table[0] != 29:
                    continue
                _, asset, schema, payload = table
                receipt = index[identity]
                path = receipt.get('evidence')
                if not isinstance(path, str) or receipt.get('release_ready') is not False or receipt != dict(
                        table_id=identity, asset_id=asset, census_schema_id=schema, source_row=29,
                        state='non_data_reference', evidence=path, release_ready=False,
                        release_disposition='private_review', reason='POS manifest or CSV profile sidecar'):
                    continue
                binding = db.execute("""SELECT (source_row=29
                    AND json_extract(payload,'$.role')='metadata'
                    AND json_extract(payload,'$.path')=?
                    AND ( ? GLOB 'native-originals/*.csv.profile.json'
                       OR ? GLOB 'address-tables/*/manifest.json'
                       OR ? GLOB 'private-production/*/row_29/address-tables/*/manifest.json'
                       OR ? GLOB 'private-production/*/row29/*/manifest.json' ))
                    FROM records WHERE catalog='assets' AND identity=? LIMIT 2
                    """, (path, path, path, path, path, asset)).fetchall()
                native = _payload(payload)
                if (binding != [(1,)] or native.get('format') != 'json'
                        or native.get('profile_method') != 'retained metadata'
                        or native.get('schema_complete') is not False or native.get('name') != path):
                    continue
                accepted[identity] = dict(receipt, reference_kind='cms_pos_sidecar', inventory=_RECONCILIATION)
        return accepted

    def resolved(self, ids, validated):
        """Keep installed outcomes, then consider unclaimed ACS and FBI identities."""
        accepted = self._retained_outcomes(ids, validated)
        missing = set(ids or ()).difference(accepted)
        if any(str(key).startswith('row-47-table-') for key in missing):
            from substancenet_master_acs_references import outcomes
            accepted = {**outcomes(self.work, missing, validated), **accepted}
        if any(str(key).startswith('row-46-table-') for key in missing):
            from substancenet_master_fbi_links import outcomes
            accepted = {**outcomes(self.work, missing.difference(accepted), validated), **accepted}
        return accepted

    def _retained_outcomes(self, ids, validated):
        """Return exact original IDs with explicit reference evidence only."""
        if not ids or not self.catalog.is_file():
            return {}
        def supported(row):
            source, state = row.get('source_row'), row.get('state')
            return type(source) is int and isinstance(state, str) and (source, state) in _SUPPORTED

        index = self._index(_RECONCILIATION, lambda r: r.get('table_id'), supported)
        candidates = set(ids).intersection(index)
        if not candidates:
            return {}
        accepted = {}
        fhwa = None
        with readonly(self.catalog) as db:
            for identity in sorted(candidates):
                row = index[identity]
                evidence = row.get('evidence')
                if (not isinstance(evidence, str) or not evidence.strip()
                        or row.get('release_ready', False) is not False
                        or row.get('release_disposition') != 'private_review'):
                    continue
                table = self._table(db, identity)
                if table is None or row['source_row'] != table[0]:
                    continue
                source, asset, schema, payload = table
                paths = _payload(payload).get('evidence')
                if not isinstance(paths, list):
                    continue
                kind = row['state']
                proof = {'state': kind, 'inventory': _RECONCILIATION, 'evidence': evidence}
                if source == 59:
                    if fhwa is None:
                        fhwa = self._fhwa_bindings()
                    if not self._fhwa_matches(db, row, table, fhwa.get(identity)):
                        continue
                    proof.update(binding_evidence=_FHWA, reference_kind='transformation_input_receipt',
                                 observation_table_id=row['observation_table_id'])
                elif kind == 'non_data_reference':
                    bound = self._index(_POPULATION, lambda r: r.get('table_id'), lambda r: True).get(identity)
                    if (row.get('binding_evidence') != _POPULATION or row.get('asset_id') != asset
                            or row.get('schema_id') != schema or row.get('revision') != FROZEN_REVISION
                            or evidence not in paths or not isinstance(row.get('reason'), str)
                            or not row['reason'].strip()
                            or bound != {k: v for k, v in row.items() if k != 'binding_evidence'}):
                        continue
                    proof['binding_evidence'] = _POPULATION
                elif kind == 'request_metadata_reference':
                    def identify(item):
                        table = item.get('table')
                        return table.get('table_id') if isinstance(table, dict) else None
                    item = self._index(_EVICTION, identify, lambda r: True).get(identity, {})
                    if (evidence != _EVICTION or item.get('disposition') != kind
                            or item['table'].get('asset_id') != asset or item['table'].get('schema_id') != schema
                            or item.get('pointer') != '/request' or item.get('revision') != FROZEN_REVISION
                            or item.get('release_disposition') != 'private_review' or item.get('path') not in paths):
                        continue
                else:  # variable dictionary: the observations must have their own validated original
                    base = row.get('canonical_table_id')
                    if (base != identity.rsplit('-', 1)[0] or base == identity
                            or not evidence.endswith('.variables.json') or paths != [evidence]
                            or not validated(base)):
                        continue
                    base_table = self._table(db, base)
                    if base_table is None or base_table[:2] != (source, asset):
                        continue
                    proof['canonical_table_id'] = base
                accepted[identity] = proof
        return accepted
