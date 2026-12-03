#!/bin/sh
# Inspect dated documentation and dashboard code only; do not request observations.
set -eu
root=$(dirname "$0")
python3 "$root/probe.py" county-2017-2018-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_USER_TECH_2017-2018.zip'
python3 "$root/probe.py" county-2018-2019-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_USER_TECH_2018-2019.zip'
python3 "$root/probe.py" county-2019-2020-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_USER_TECH_2019-2020.zip'
python3 "$root/probe.py" county-2020-2021-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF%202020-2021_User_Tech.zip'
python3 "$root/probe.py" county-2021-2022-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF%202021-2022_User_Tech.zip'
python3 "$root/probe.py" county-2022-2023-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF_User%20Tech.zip'
python3 "$root/probe.py" county-2023-2024-guide GET 'https://data.hrsa.gov/DataDownload/AHRF/AHRF%202023-2024%20User%20Tech.zip'
python3 "$root/probe.py" clinician-doc GET 'https://data.hrsa.gov/Content/Documents/topics/AHRF%20Definition.pdf'
python3 "$root/probe.py" clinician-script GET 'https://data.hrsa.gov/Scripts/topics/dashboard/AHRFClinician.js'
