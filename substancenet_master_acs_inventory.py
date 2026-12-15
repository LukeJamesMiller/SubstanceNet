"""Bind frozen ACS 2012–2016 county extracts to sequence receipts (not coverage)."""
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


def inventory(work):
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
                if not match or table.get('name') != path or not asset.get('acquired'):
                    continue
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
                member = receipt['members'][kind]
                state = 'receipt_bound' if (
                    receipt['jurisdiction'], receipt['sequence'], member['sha256'],
                    member['bytes'], member['county_rows']
                ) == (jurisdiction, sequence, asset.get('sha256'), asset['size_bytes'], table.get('row_count')) else 'receipt_mismatch'
                counts[state] += 1
                out.write(json.dumps(dict(state=state, table_id=table['table_id'], asset_id=asset['asset_id'],
                                          receipt_path=receipt_path, revision=EVIDENCE_REVISION,
                                          member_key=kind, receipt=receipt)) + '\n')
            git.stdin.close()
            if git.wait():
                raise RuntimeError('Git receipt reader failed')
            out.flush()
            os.replace(pending, work / 'acs-2016-bindings.jsonl')
        finally:
            if git.poll() is None:
                git.terminate()
            pending.unlink(missing_ok=True)
            db.close()
    return dict(counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    print(json.dumps(inventory(parser.parse_args().work)))
