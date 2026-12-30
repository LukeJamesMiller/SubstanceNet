"""Reconcile the first snapshot's report roster with recorded reconstruction checks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'snapshots/first-2025-12/row_44'
GAPS = 'local-report-failures.json'
ROSTER = 'annual-report-candidates.json'
DISTRICT = 'DC-500'


def read(name):
    """Read a saved source record without contacting HUD."""
    return json.loads((SOURCE / name).read_text())


def reconcile():
    """Account for each proposed report, distinguishing editions from count dates."""
    manifest = read('manifest.json')['files']
    failures = read(GAPS)
    district_rows = read('dc-subgroups-issues.json')['subgroup_rows_by_count_date']
    summaries = read('dc-totals-issues.json')
    assert summaries['reconstructed_rows'] == 2 * len(district_rows) == 18
    assert summaries['measure_cells'] == 4 * summaries['reconstructed_rows']
    accounted = set()
    missing = set()
    for year, edition in sorted(read(ROSTER).items()):
        prefix = 'regional-counts' if year == '2023' else 'regional-counts-' + year
        issues = read(prefix + '-issues.json')
        for suffix in ('.csv', '-issues.json', '-dictionary.json'):
            assert prefix + suffix in manifest
        parsed = issues['rows_by_count_date']
        region_keys = set()
        gaps = []
        rows = sum(parsed.values())
        assert sum(issues['cells_by_flag'].values()) == 4 * rows
        for code in edition['codes']:
            name = f'CoC_PopSub_CoC_{code}-{year}_{code[:2]}_{year}.pdf'
            address = 'https://files.hudexchange.info/reports/published/' + name
            if address in failures:
                gap = failures[address]
                assert (gap['year'], gap['code'], gap['status']) == (year, code, 404)
                assert name not in manifest
                gaps.append(code)
                missing.add(address)
                continue
            sidecar = read(name + '.sidecar.json')
            assert sidecar['source_address'] == address and sidecar['sha256'] == manifest[name]
            assert sidecar['native_geography'] == 'Continuum of Care: ' + code
            date = sidecar['coverage_start']
            if code == DISTRICT:
                rows += district_rows[date] + 2
            else:
                region_keys.add(f'{code} / {date}')
            assert name not in accounted
            accounted.add(name)
        assert region_keys == set(parsed)
        print(year, len(edition['codes']), len(region_keys) + 1, rows, rows * 4, ', '.join(gaps) or 'none', sep=' | ')
    assert set(failures) == missing
    assert accounted == {name for name in manifest if name.endswith('.pdf')}


if __name__ == '__main__':
    reconcile()
