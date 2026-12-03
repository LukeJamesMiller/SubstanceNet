# HUD Comprehensive Housing Affordability Strategy: dating the county tables

The [May 2018 CPD Maps Desk Guide](https://files.hudexchange.info/resources/documents/CPD-Maps-Desk-Guide.pdf), printed page 63, identifies CHAS as the source for the renter and owner cost-burden tables. It distinguishes costs greater than 30% and greater than 50%. May 2018 dates the guide, not the observations. The [report configuration](evidence/cpdmaps-report-config.json) identifies the county reporting level by `GEOID`. Neither establishes the pooled period of the tested county layer. The guide's 2006–2010 discussion of low- and moderate-income area eligibility does not date these housing observations.

The county layer metadata returned 404. The county configuration returned 200 with no content. The HUD User sitemap returned an empty 202. The agency and catalog leads below produced no dated county-file inventory. The earlier HUD GIS test remains Ready on HUD's public-domain route. No token or additional county data were requested. Look for a publisher-dated CHAS release manifest before assigning an edition. Do not attach the dates of another hosted service to this layer.

## Documentation requests

The worker's call limit interrupted the investigation. Each receipt preserves the request address, UTC time, original byte count and original SHA-256. Nine website responses contain incidental form or beacon tokens. Their original bytes were privately quarantined before replacement. The receipts identify the sanitized files, sizes, hashes and redaction counts. No numerical data were redacted. The [capture program](probe.py) made the requests; the [review program](sanitize_review.py) made the additional redactions offline.

| Requested document | HTTP status | Original bytes | Address, time and hashes |
|---|---:|---:|---|
| [census-custom-tables.html](https://www.census.gov/programs-surveys/acs/data/custom-tables.html) | 200 | 345,037 | [Receipt](evidence/census-custom-tables.html.json) |
| [census-special-data-tables.html](https://www.census.gov/programs-surveys/acs/data/data-tables/special-tables.html) | 404 | 27,248 | [Receipt](evidence/census-special-data-tables.html.json) |
| [county-layer-direct.xml](https://egis.hud.gov/arcgis/rest/services/cpdmaps/AcsThematicCounty/MapServer/4/metadata) | 404 | 590 | [Receipt](evidence/county-layer-direct.xml.json) |
| [cpd-maps-desk-guide.pdf](https://files.hudexchange.info/resources/documents/CPD-Maps-Desk-Guide.pdf) | 200 | 2,596,651 | [Receipt](evidence/cpd-maps-desk-guide.pdf.json) |
| [cpdmaps-appTools.js](https://egis.hud.gov/cpdmaps/app/appTools.js) | 200 | 8,642 | [Receipt](evidence/cpdmaps-appTools.js.json) |
| [cpdmaps-county-config.json](https://egis.hud.gov/CpdWebServicesJs/Config/DataService/layerConfigs/CHASCounty) | 200 | 0 | [Receipt](evidence/cpdmaps-county-config.json.json) |
| [cpdmaps-home.html](https://egis.hud.gov/cpdmaps/) | 200 | 68,144 | [Receipt](evidence/cpdmaps-home.html.json) |
| [cpdmaps-layerTree.js](https://egis.hud.gov/cpdmaps/app/layerTree.js) | 200 | 120,669 | [Receipt](evidence/cpdmaps-layerTree.js.json) |
| [cpdmaps-main.js](https://egis.hud.gov/cpdmaps/scripts/main.js) | 200 | 31,733 | [Receipt](evidence/cpdmaps-main.js.json) |
| [cpdmaps-moreinfo.json](https://egis.hud.gov/CpdWebServicesJs/Config/DataService/appConfig/MoreInfoURL) | 200 | 94 | [Receipt](evidence/cpdmaps-moreinfo.json.json) |
| [cpdmaps-report-config.json](https://egis.hud.gov/CpdWebServicesJs/Acs/ReportService/reportConfig) | 200 | 2,185 | [Receipt](evidence/cpdmaps-report-config.json.json) |
| [cpdmaps-report.js](https://egis.hud.gov/cpdmaps/app/report.js) | 200 | 50,026 | [Receipt](evidence/cpdmaps-report.js.json) |
| [cpdmaps-service-index.json](https://egis.hud.gov/CpdWebServicesJs/Config/DataService/mapServiceLayers) | 200 | 18,127 | [Receipt](evidence/cpdmaps-service-index.json.json) |
| [federal-inventory.json](https://catalog.data.gov/api/3/action/package_search?q=title%3A%22Comprehensive%20Housing%20Affordability%20Strategy%22&rows=20) | 404 | 36 | [Receipt](evidence/federal-inventory.json.json) |
| [hud-chas-legacy-office.html](https://www.hud.gov/program_offices/comm_planning/chas) | 404 | 149,167 | [Receipt](evidence/hud-chas-legacy-office.html.json) |
| [hud-cpd-systems.html](https://www.hud.gov/program_offices/comm_planning/systems) | 404 | 149,170 | [Receipt](evidence/hud-cpd-systems.html.json) |
| [hud-cpdmaps-resources.html](https://www.hud.gov/offices/cpd/about/conplan/cpdmaps) | 404 | 149,158 | [Receipt](evidence/hud-cpdmaps-resources.html.json) |
| [hudexchange-chas-faq.html](https://www.hudexchange.info/faqs/programs/consolidated-plan/) | 404 | 26,162 | [Receipt](evidence/hudexchange-chas-faq.html.json) |
| [hudexchange-chas.html](https://www.hudexchange.info/programs/consolidated-plan/chas/) | 404 | 26,162 | [Receipt](evidence/hudexchange-chas.html.json) |
| [hudexchange-consolidated-plan.html](https://www.hudexchange.info/programs/consolidated-plan/) | 404 | 26,162 | [Receipt](evidence/hudexchange-consolidated-plan.html.json) |
| [hudexchange-robots.txt](https://www.hudexchange.info/robots.txt) | 404 | 26,162 | [Receipt](evidence/hudexchange-robots.txt.json) |
| [huduser-sitemap.xml](https://www.huduser.gov/sitemap.xml) | 202 | 0 | [Receipt](evidence/huduser-sitemap.xml.json) |
