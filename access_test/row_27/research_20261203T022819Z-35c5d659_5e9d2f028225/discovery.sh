#!/bin/sh
# Read product pages and policy leads. None of these addresses requests an observation.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" topic GET https://data.hrsa.gov/topics/health-workforce/shortage-areas
python3 "$root/probe.py" site-policy GET https://data.hrsa.gov/about/website-disclaimer
python3 "$root/probe.py" agency-policy GET https://www.hrsa.gov/about/website-disclaimers
python3 "$root/probe.py" workforce GET https://bhw.hrsa.gov/workforce-shortage-areas/shortage-designation
python3 "$root/probe.py" download-index GET https://data.hrsa.gov/data/download
python3 "$root/probe.py" find-form GET https://data.hrsa.gov/tools/shortage-area/hpsa-find
python3 "$root/probe.py" gis-directory GET 'https://gisportal.hrsa.gov/arcgis/rest/services?f=pjson'
