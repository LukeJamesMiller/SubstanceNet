#!/bin/sh
# Read the publisher's product context and catalog entries before the test.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" program-topic GET 'https://bhw.hrsa.gov/data-research/access-data-tools/area-health-resources-files'
python3 "$root/probe.py" portal-topic GET 'https://data.hrsa.gov/topics/health-workforce/ahrf'
python3 "$root/probe.py" catalog GET 'https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22Area%20Health%20Resources%20Files%22&limit=30'
python3 "$root/probe.py" gis-catalog GET 'https://gisportal.hrsa.gov/server/rest/services?f=pjson'
