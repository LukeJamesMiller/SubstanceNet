"""Record the reviewed FY 2022 raw replay command and validate the historical target."""
import json
from pathlib import Path
from recover_fmr import fetch

TARGET = 'https://web.archive.org/web/20220323183529id_/http://www.huduser.gov/portal/datasets/fmr/fmr2022/FY22_FMRs.xlsx'
BASE = Path(__file__).resolve().parent


def main():
    """Use HTTPS to Wayback with the exact redirect's HTTP publisher capture key."""
    record = json.loads((BASE / 'receipts/fy2022-lookup.json').read_bytes())
    if record['reviewable_redirect'] != TARGET:
        raise ValueError('Recorded replay redirect changed')
    fetch('fy2022-capture', TARGET)


if __name__ == '__main__':
    main()
