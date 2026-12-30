"""Run a bounded metadata search for the missing CDC county rolling windows."""
import argparse
import os
from urllib.parse import urlencode
from archive_transport import QUARANTINE, RECEIPTS, fetch

POLICIES = {
    'wayback': 'web.archive.org', 'archive': 'archive.org', 'data': 'data.cdc.gov',
    'icpsr': 'www.icpsr.umich.edu', 'crossref': 'api.crossref.org',
    'drp': 'www.datarescueproject.org', 'zenodo': 'zenodo.org',
}
ASSET = 'gb4e-yj24'
DATA = 'https://data.cdc.gov'
ARCHIVE = 'https://web.archive.org/cdx/search/cdx?'
DASHBOARD = 'www.cdc.gov/nchs/nvss/vsrr/prov-county-drug-overdose.htm'
PORTAL = ('data.cdc.gov/National-Center-for-Health-Statistics/'
          'VSRR-Provisional-County-Level-Drug-Overdose-Death-/gb4e-yj24')


def capture_index(name, original, limit=18):
    """Request distinct captured URLs, not revision comparisons."""
    parameters = {'url': original, 'from': '2021', 'to': '2026', 'output': 'json',
                  'filter': 'statuscode:200', 'collapse': 'urlkey', 'limit': limit}
    fetch(name, ARCHIVE + urlencode(parameters), 'robots-wayback')


def main():
    """Run one foreground search batch and retain receipts inside the job."""
    os.umask(0o077)
    QUARANTINE.mkdir(exist_ok=True)
    RECEIPTS.mkdir(exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', choices=('policies', 'wayback', 'discovery', 'publisher'))
    arguments = parser.parse_args()
    if arguments.batch == 'policies':
        for label, host in POLICIES.items():
            fetch(f'robots-{label}', f'https://{host}/robots.txt')
    if arguments.batch == 'wayback':
        capture_index('cdx-legacy-download', 'data.cdc.gov/api/views/gb4e-yj24/*')
        capture_index('cdx-v3-download', 'data.cdc.gov/api/v3/views/gb4e-yj24/*')
        capture_index('cdx-resource', 'data.cdc.gov/resource/gb4e-yj24*')
        capture_index('cdx-dashboard', DASHBOARD)
        capture_index('cdx-portal', PORTAL + '*')
    if arguments.batch == 'publisher':
        fetch('doi-crossref', 'https://api.crossref.org/works/10.15620/cdc/20250305009', 'robots-crossref')
        parameters = {'search_context': 'data.cdc.gov', 'q': ASSET, 'limit': '15'}
        fetch('publisher-asset-search', DATA + '/api/catalog/v1?' + urlencode(parameters), 'robots-data')
    if arguments.batch == 'discovery':
        fetch('archive-terms', 'https://archive.org/about/terms.php', 'robots-archive')
        parameters = {'q': '"gb4e-yj24" OR "VSRR Provisional County-Level Drug Overdose Death Counts"',
                      'fl[]': 'identifier,title,description,licenseurl', 'rows': '12', 'output': 'json'}
        fetch('archive-catalog', 'https://archive.org/advancedsearch.php?' + urlencode(parameters), 'robots-archive')
        fetch('datalumos-home', 'https://www.icpsr.umich.edu/web/pages/datalumos/index.html', 'robots-icpsr')
        fetch('drp-home', 'https://www.datarescueproject.org/', 'robots-drp')
        parameters = {'q': '"gb4e-yj24" OR "VSRR Provisional County-Level Drug Overdose Death Counts"', 'size': '12'}
        fetch('zenodo-catalog', 'https://zenodo.org/api/records?' + urlencode(parameters), 'robots-zenodo')


if __name__ == '__main__':
    main()
