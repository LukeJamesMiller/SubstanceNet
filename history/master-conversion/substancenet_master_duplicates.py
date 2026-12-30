"""Inventory duplicate reconciliation candidates without choosing source precedence."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def inventory(work):
    candidates = defaultdict(list)
    with (work / 'output-reconciliation.jsonl').open() as stream:
        for line in stream:
            item = json.loads(line)
            if item['state'] == 'candidate':
                candidates[item['table_id']].append(item)
    output = work / 'duplicate-candidates.jsonl'
    temp = output.with_suffix('.tmp')
    counts = Counter()
    with temp.open('w') as stream:
        for table, items in sorted(candidates.items()):
            if len(items) < 2:
                continue
            signatures = []
            for item in items:
                manifest = json.loads((work / item['manifest']).read_text())
                signatures.append((item['fingerprint'], manifest['descriptor'],
                                   [(f.get('sha256'), f['size']) for f in manifest['data_files']],
                                   item['rows'], item['disposition']))
            equivalent = (all(d for _, _, files, _, _ in signatures for d, _ in files)
                          and all(s == signatures[0] for s in signatures[1:]))
            same_payload_and_descriptor = (
                all(d for _, _, files, _, _ in signatures for d, _ in files)
                and all(s[1:] == signatures[0][1:] for s in signatures[1:]))
            state = ('matching_receipts' if equivalent else
                     'matching_payload_and_descriptor' if same_payload_and_descriptor else
                     'requires_review')
            counts[state] += 1
            stream.write(json.dumps(dict(table_id=table, state=state, candidates=items), sort_keys=True) + '\n')
    temp.replace(output)
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(inventory(parser.parse_args().work), sort_keys=True))
