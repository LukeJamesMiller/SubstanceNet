"""Capture new documentation leads for the historical BEA CAINC35 table."""

import argparse
import importlib.util
from pathlib import Path

ARTIFACT_DIRECTORY = Path(__file__).resolve().parent
PRIOR_DIRECTORY = ARTIFACT_DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_72465491415d'
LEADS = {
    'regional-archive.html': 'https://apps.bea.gov/histdatacore/Regional_Accounts_new.html',
    'county-income-2022-release.html': 'https://www.bea.gov/news/2023/personal-income-county-and-metropolitan-area-2022',
    'county-income-2015-release.html': 'https://www.bea.gov/news/2016/personal-income-county-and-metropolitan-area-2015',
    'local-income-archive-search.html': 'https://www.bea.gov/news/archive?field_related_product_target_id=All&created_1=All&title=Local+Area+Personal+Income',
    'county-income-archive-search.html': 'https://www.bea.gov/news/archive?field_related_product_target_id=All&created_1=All&title=Personal+Income+by+County',
    'survey-of-current-business.html': 'https://apps.bea.gov/scb/',
    'scb-issues.html': 'https://apps.bea.gov/scb/issues.htm',
    'scb-subjects.html': 'https://apps.bea.gov/scb/subjects.htm',
    'scb-state-local.html': 'https://apps.bea.gov/scb/subjects/state-local.htm',
    'scb-2023-comprehensive-update.html': 'https://apps.bea.gov/scb/issues/2023/12-december/1223-regional-comprehensive-update.htm',
    'scb-2023-update-preview.html': 'https://apps.bea.gov/scb/issues/2023/08-august/0823-rea-preview.htm',
    'scb-county-income-2020.html': 'https://apps.bea.gov/scb/issues/2022/03-march/0322-county-gdp.htm',
    'county-income-2020-release.html': 'https://www.bea.gov/news/2021/personal-income-county-and-metropolitan-area-2020',
    'local-income-2015-release.html': 'https://www.bea.gov/news/2016/local-area-personal-income-2015',
    'county-income-2022-release-workbook.head': 'https://www.bea.gov/sites/default/files/2023-11/lapi1123.xlsx',
    'county-income-2022-release-workbook.xlsx': 'https://www.bea.gov/sites/default/files/2023-11/lapi1123.xlsx',
}


def main():
    """Run only explicitly listed paths checked against the saved robots rules."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('leads', choices=LEADS, nargs='+')
    arguments = parser.parse_args()
    # Reuse the prior receipt writer, per-request timeout, and no-redirect handler.
    specification = importlib.util.spec_from_file_location('prior_bea_probe', PRIOR_DIRECTORY / 'probe.py')
    if specification is None or specification.loader is None:
        raise RuntimeError('Could not load the prior BEA access probe.')
    capture_module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(capture_module)
    capture_module.EVIDENCE = ARTIFACT_DIRECTORY / 'evidence'
    capture_module.EVIDENCE.mkdir(exist_ok=True)
    for name in arguments.leads:
        method = 'HEAD' if name.endswith('.head') else 'GET'
        capture_module.capture(method, name, LEADS[name])


if __name__ == '__main__':
    main()
