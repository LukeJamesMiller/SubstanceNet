"""Select receipt-backed builds, not source precedence or release coverage."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import NamedTemporaryFile


def signature(manifest):
    descriptor = dict(manifest['descriptor'])
    metadata = descriptor.pop('metadata', {})
    data = [{k: v for k, v in f.items() if k != 'relative_path'} for f in manifest['data_files']]
    if not data or any(not f.get('sha256') for f in data):
        raise ValueError('Missing payload digest in receipt')
    return (descriptor, data, manifest['record_identity'], manifest['physical_schema_sha256'], manifest['row_count']), metadata


def select(work):
    groups = defaultdict(list)
    for line in (work / 'validated-receipt-bindings.jsonl').open():
        row = json.loads(line)
        groups[row['table_id']].append(row)
    counts = Counter()
    with NamedTemporaryFile(mode='w', dir=work, delete=False) as stream:
        for table, candidates in sorted(groups.items()):
            bound = [r for r in candidates if r['receipt_binding'] in ('receipt_bound', 'checkpoint_bound')]
            chosen = None
            if len(bound) == 1:
                state, chosen = 'unique_validated_receipt', bound[0]
            elif len(bound) == 2:
                manifests = [json.loads((work / r['manifest']).read_text()) for r in bound]
                (a, m), (b, n) = map(signature, manifests)
                state = 'ambiguous_validated_receipts'
                if a == b:
                    for idx, (full, projected) in enumerate(((m,n),(n,m))):
                        census = full.get('census_table', {})
                        if (census.get('table_id') == table and projected
                                and all(k in census and census[k] == v for k,v in projected.items())):
                            chosen, state = bound[idx], 'identical_payload_full_census_metadata'
                            break
            else:
                state = 'ambiguous_validated_receipts' if bound else 'no_validated_receipt'
            counts[state] += 1
            stream.write(json.dumps(dict(table_id=table, state=state, selected=chosen,
                                         candidates=candidates if len(candidates)>1 else [])) + '\n')
    Path(stream.name).replace(work / 'selected-candidate-builds.jsonl')
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(select(parser.parse_args().work), sort_keys=True))
