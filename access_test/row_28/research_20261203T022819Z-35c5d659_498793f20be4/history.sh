#!/bin/sh
# Read official history leads. Catalog audit rows are not health center observations.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" uds-doc GET 'https://data.hrsa.gov/topics/health-centers/uds'
python3 "$root/probe.py" archive-finder-log GET 'https://healthdata.gov/resource/yhav-5i3v.json?%24select=update_date%2Crows%2Cmetadata_published%2Carchive_link&%24order=update_date&%24limit=20'
python3 "$root/probe.py" archive-warehouse-log GET 'https://healthdata.gov/resource/ey7t-5cmd.json?%24select=update_date%2Crows%2Cmetadata_published%2Carchive_link&%24order=update_date&%24limit=20'
