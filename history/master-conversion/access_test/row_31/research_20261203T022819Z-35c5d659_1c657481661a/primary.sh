#!/bin/sh
# Read the linked product page and metadata. The county data test is header-only.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" official-topic GET 'https://data.hrsa.gov/topics/health-workforce/nchwa/ahrf'
python3 "$root/probe.py" county-sas-headers HEAD 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_2024-2025_SAS.zip'
python3 "$root/probe.py" county-2017-2018-headers HEAD 'https://data.hrsa.gov/DataDownload/AHRF/ahrf2018.asc'
python3 "$root/probe.py" county-2015-2016-headers HEAD 'https://data.hrsa.gov/DataDownload/AHRF/ahrf2016.asc'
python3 "$root/probe.py" county-2024-2025-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_USER_TECH_2024-2025.zip'
python3 "$root/probe.py" county-2016-2017-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_USER_TECH_2016-2017.zip'
python3 "$root/probe.py" county-2015-2016-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_USER_TECH_2015-2016.zip'
python3 "$root/probe.py" gis-bhw GET 'https://gisportal.hrsa.gov/server/rest/services/BHW?f=pjson'
