#!/bin/sh
# The direct product usage notice says Usage limitations: None.
# Test only the smaller direct workbook and check headers for both file formats.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" workbook-headers HEAD 'https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx'
python3 "$root/probe.py" csv-headers HEAD 'https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites.csv'
python3 "$root/probe.py" workbook-test GET 'https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx'
# Explore archive catalog metadata and web-service documentation, not feature queries.
python3 "$root/probe.py" finder-archive GET 'https://healthdata.gov/api/views/yhav-5i3v.json'
python3 "$root/probe.py" warehouse-archive GET 'https://healthdata.gov/api/views/ey7t-5cmd.json'
python3 "$root/probe.py" gis-layer GET 'https://gisportal.hrsa.gov/server/rest/services/HealthCareFacilities/PrimaryHealthCareFacilities_FS/MapServer/0?f=pjson'
python3 "$root/probe.py" web-guide GET 'https://data.hrsa.gov/Content/Documents/data-services/DeveloperGuide.pdf'
