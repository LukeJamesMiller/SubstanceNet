"""Try a single public timestamp lookup per selected, selector-confirmed annual workbook."""
import json
import time
from recover_fmr import BODIES, RECEIPTS, fetch

CASES = {
    2026: ('20251001000000', 'FY26_FMRs.xlsx'),
    2025: ('20240901000000', 'FY25_FMRs.xlsx'),
    2017: ('20161001000000', 'FY2017_4050_FMR.xlsx'),
    2024: ('20230910000000', 'FY24_FMRs.xlsx'),
}
SELECTOR = 'selector-capture.body'
PREFIX = 'https://web.archive.org/web/'
ORIGIN = 'https://www.huduser.gov'


def main():
    """Try the bounded batch and at most one validated time redirect per file."""
    selector = (BODIES / SELECTOR).read_bytes()
    for year, (timestamp, filename) in CASES.items():
        path = f'/portal/datasets/fmr/fmr{year}/{filename}'
        if f'href="{path}"'.encode().lower() not in selector.lower():
            raise ValueError(f'No confirmed selector path for FY {year}')
        name = f'fy{year}-lookup'
        fetch(name, f'{PREFIX}{timestamp}id_/{ORIGIN}{path}')
        receipt = json.loads((RECEIPTS / f'{name}.json').read_bytes())
        target = receipt.get('reviewable_redirect', '')
        if target and target.endswith(path):
            time.sleep(2)
            fetch(f'fy{year}-capture', target)
        if receipt['headers'].get('Retry-After') or receipt.get('status') == 429:
            break
        time.sleep(2)


if __name__ == '__main__':
    main()
