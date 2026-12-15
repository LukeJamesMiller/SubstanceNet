"""Bind frozen ACS county extracts to recorded sequence or publication receipts."""
import argparse
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tempfile
from collections import Counter

from substancenet_master_catalog import EVIDENCE_REVISION


def published_selector(path):
    match = re.fullmatch(r'2020-2024/(B[A-Z0-9]+|C[A-Z0-9]+)/county\.parquet', path)
    return match.group(1) if match else None


def inventory(work, published=False):
    counts = Counter()
    db = sqlite3.connect((work / 'inputs/catalog.sqlite3').resolve().as_uri() + '?mode=ro', uri=True)
    rows = db.execute("""SELECT t.payload,a.payload FROM records t JOIN records a
        ON a.catalog='assets' AND a.identity=t.asset_id WHERE t.catalog='tables' AND t.source_row=47""")
    with subprocess.Popen(['git', 'cat-file', '--batch'], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as git, tempfile.NamedTemporaryFile(
                              dir=work, mode='w', encoding='utf8', delete=False) as out:
        previous = None
        pending = Path(out.name)
        try:
            for t, a in rows:
                table, asset = json.loads(t), json.loads(a)
                path = asset.get('path', '')
                match = re.fullmatch(r'2012-2016/([a-z]{2})/([0-9]{4})/([em])\.csv\.gz', path)
                published_table = published_selector(path) if published else None
                if not (published_table if published else match) or table.get('name') != path or not asset.get('acquired'):
                    continue
                if published:
                    receipt_path = f'snapshots/first-2025-12/row_47/2020-2024/{published_table}/receipt.json'
                    kind = 'county.parquet'
                else:
                    jurisdiction, sequence, kind = match.groups()
                    receipt_path = f'snapshots/first-2025-12/row_47/2012-2016/{jurisdiction}/{sequence}/receipt.json'
                if previous != receipt_path:
                    git.stdin.write(f'{EVIDENCE_REVISION}:{receipt_path}\n'.encode())
                    git.stdin.flush()
                    header = git.stdout.readline().split()
                    if len(header) != 3 or header[1] != b'blob':
                        raise ValueError(f'Unavailable frozen receipt: {receipt_path}')
                    receipt = json.loads(git.stdout.read(int(header[2])))
                    if git.stdout.read(1) != b'\n':
                        raise ValueError('Invalid Git batch frame')
                    previous = receipt_path
                if published:
                    member = receipt['outputs'][kind]
                    equal = (receipt['table_id'], member['sha256'], member['bytes'], member['rows'], receipt['county_rows']) == (
                        published_table, asset.get('sha256'), asset['size_bytes'], table.get('row_count'), table.get('row_count'))
                    state = 'receipt_bound' if equal else 'receipt_mismatch'
                else:
                    member = receipt['members'][kind]
                    state = 'receipt_bound' if (
                        receipt['jurisdiction'], receipt['sequence'], member['sha256'],
                        member['bytes'], member['county_rows']
                    ) == (jurisdiction, sequence, asset.get('sha256'), asset['size_bytes'], table.get('row_count')) else 'receipt_mismatch'
                counts[state] += 1
                out.write(json.dumps(dict(state=state, table_id=table['table_id'], asset_id=asset['asset_id'], schema_id=table['schema_id'],
                                          receipt_path=receipt_path, revision=EVIDENCE_REVISION,
                                          member_key=kind, receipt=receipt)) + '\n')
            git.stdin.close()
            if git.wait():
                raise RuntimeError('Git receipt reader failed')
            out.flush()
            os.replace(pending, work / ('acs-2024-bindings.jsonl' if published else 'acs-2016-bindings.jsonl'))
        finally:
            if git.poll() is None:
                git.terminate()
            pending.unlink(missing_ok=True)
            db.close()
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--published-2024', action='store_true')
    args = parser.parse_args()
    print(json.dumps(inventory(args.work, args.published_2024)))
