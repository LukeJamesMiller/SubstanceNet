#!/bin/sh
# Read catalog and product documentation only. No site observations are requested.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" hhs-sites GET 'https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22Health%20Center%20Service%20Delivery%22&limit=50'
python3 "$root/probe.py" hhs-finder GET 'https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22Find%20a%20Health%20Center%22&limit=25'
python3 "$root/probe.py" gis-dev GET 'https://data.hrsa.gov/tools/gis-developer-tools'
python3 "$root/probe.py" topic GET 'https://data.hrsa.gov/topics/health-centers'
python3 "$root/probe.py" robots-findahealthcenter.hrsa.gov GET 'https://findahealthcenter.hrsa.gov/robots.txt'
