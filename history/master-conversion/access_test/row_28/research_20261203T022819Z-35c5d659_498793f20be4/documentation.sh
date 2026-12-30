#!/bin/sh
# Read documented metadata, public program pages, and service definitions.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" sites-topic GET 'https://data.hrsa.gov/topics/service-delivery-sites'
python3 "$root/probe.py" sites-codebook GET 'https://data.hrsa.gov/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites_Data_Download_Metadata.xlsx'
python3 "$root/probe.py" finder-shell GET 'https://findahealthcenter.hrsa.gov/'
python3 "$root/probe.py" gis-metadata GET 'https://gisportal.hrsa.gov/server/rest/services/HealthCareFacilities/PrimaryHealthCareFacilities_FS/MapServer?f=pjson'
python3 "$root/probe.py" web-services GET 'https://data.hrsa.gov/tools/web-services'
python3 "$root/probe.py" web-registration GET 'https://data.hrsa.gov/tools/web-services/registration'
