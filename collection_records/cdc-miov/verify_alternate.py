"""Check documentation and summarize model flags without requesting individual rates."""
import urllib.parse

from probe_successor import CDC, PORTAL, fetch

COUNTY_TABLE = 'psx4-wq38'
PROFILES = {
    'early-model': 'v2g4-wqg2',
    'miov-county': COUNTY_TABLE,
    'vsrr-county': 'gb4e-yj24',
    'national-rates': '95ax-ymtc',
}
DICTIONARY_ID = '4cd4fb74-439d-434e-8363-912cb84d1bcc'
QUERY = {
    '$select': 'period,rate_m,data_as_of,ttm_date_range,count(*) as source_rows,count(distinct geoid) as distinct_geoids',
    '$where': "intent = 'Drug_OD' AND period IN ('2022','2023','2024','2025','TTM')",
    '$group': 'period,rate_m,data_as_of,ttm_date_range',
    '$order': 'period,rate_m',
    '$limit': 30,
}


def run():
    """Request a grouped coverage profile and two publisher documentation routes."""
    for label, identifier in PROFILES.items():
        fetch(label, f'{PORTAL}/api/views/{identifier}.json')
    query = urllib.parse.urlencode(QUERY)
    fetch('miov-overdose-flag-coverage', f'{PORTAL}/resource/{COUNTY_TABLE}.json?{query}')
    fetch('miov-data-dictionary', f'{PORTAL}/api/views/{COUNTY_TABLE}/files/{DICTIONARY_ID}?download=true&filename=Injury_DataDictionary.xlsx')
    fetch('miov-methods-landing', f'{CDC}/injury-violence-data/data-vis/index.html')
    fetch('vsrr-county-documentation', f'{CDC}/nchs/nvss/vsrr/prov-county-drug-overdose.htm')
    interval_query = QUERY.copy()
    interval_query['$where'] += " AND rate_m = 1 AND rate >= 0 AND rate_m_ci IS NOT NULL AND rate_m_ci != '-999'"
    encoded_interval_query = urllib.parse.urlencode(interval_query)
    fetch('miov-modeled-rate-interval-coverage', f'{PORTAL}/resource/{COUNTY_TABLE}.json?{encoded_interval_query}')


if __name__ == '__main__':
    run()
