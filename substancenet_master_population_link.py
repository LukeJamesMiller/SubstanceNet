"""Bind frozen partition evidence to validated wide builds, without claiming packaging."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def records(path):
    with path.open() as stream:
        yield from map(json.loads, stream)


def link(work):
    selected = {r['table_id']: r['selected'] for r in records(work / 'selected-candidate-builds.jsonl')}

    @lru_cache(maxsize=32)
    def manifest(path):
        return json.loads((work / path).read_text())

    partitions = list(records(work / 'population-partition-bound.jsonl'))
    endpoints = {}
    for row in partitions:
        key = row['original_path']
        endpoints[key] = max(endpoints.get(key, 0), row['original_logical_record_range'][1])
    counts = Counter()
    with NamedTemporaryFile(mode='w', dir=work, delete=False) as stream:
        for row in partitions:
            original = row['catalog_bindings']['original']
            build = selected.get(original['table_id'])
            state = 'no_selected_original'
            if build:
                m = manifest(build['manifest'])
                d = m['descriptor']
                a = d['artifact']
                reader = d['reader']
                start, end = row['original_logical_record_range']
                fields = [f['native_name'] for f in d['fields']]
                if (d['table_id'], d['schema_id'], a['asset_id'], a['sha256'], a['size']) != (
                    original['table_id'], original['schema_id'], original['asset_id'], row['original_sha256'], row['original_size']
                ):
                    state = 'original_identity_mismatch'
                elif fields != row['native_fields'] or not 1 <= start <= end <= m['row_count'] or m['row_count'] != endpoints[row['original_path']]:
                    state = 'field_or_range_mismatch'
                elif reader['format'] != 'csv' or reader['header_records'] != 1:
                    state = 'selector_convention_unverified'
                else:
                    state = 'validated_wide_build_bound'
                    row['wide_build'] = build
                    row['partition_range_convention'] = 'one_based_recipe_data_ordinal; not a master selector'
            row['wide_build_binding'] = state
            counts[state] += 1
            stream.write(json.dumps(row, sort_keys=True) + '\n')
    Path(stream.name).replace(work / 'population-wide-build-links.jsonl')
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(link(parser.parse_args().work), sort_keys=True))
