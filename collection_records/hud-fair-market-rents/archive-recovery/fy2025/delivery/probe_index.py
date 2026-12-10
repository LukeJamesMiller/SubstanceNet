"""Find a distinct capture of the archived HUD selector's FY 2025 base workbook."""
from urllib.parse import urlencode
from recover_fmr import fetch

ATTACHMENT = 'https://www.huduser.gov/portal/datasets/fmr/fmr2025/FY25_FMRs.xlsx'
KNOWN_TIMEOUT = '20240815111809'
CDX = 'https://web.archive.org/cdx/search/cdx'
AVAILABILITY = 'https://archive.org/wayback/available'

if __name__ == '__main__':
    # Query the exact attachment, not the previously failed broad workbook index.
    cdx_parameters = {'url': ATTACHMENT, 'matchType': 'exact', 'output': 'json',
                      'from': '20240814', 'to': '20250426', 'filter': 'statuscode:200', 'limit': '30'}
    fetch('exact-cdx', f'{CDX}?{urlencode(cdx_parameters)}')
    # Query near the end of the pre-revision interval for a different nearest capture.
    fetch('availability-april', f"{AVAILABILITY}?{urlencode({'url': ATTACHMENT, 'timestamp': '20250426'})}")
