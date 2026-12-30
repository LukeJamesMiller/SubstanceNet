# Row 46: FBI Crime Data Explorer participation inventory

The [unsigned FBI participation inventory][participation] and retained [download selector code][page-bundle] establish **428 displayed National Incident-Based Reporting System (NIBRS) incident archive choices for 2017–2025**. The selector covers 50 states and the District of Columbia. It does not display a territory or a national option in this incident selector. These are choices, not verified ZIPs, complete reporting panels, or evidence that a jurisdiction supplied drug-property records.

| Reporting year | Jurisdictions displayed |
|---|---:|
| 2017 | 37 |
| 2018 | 43 |
| 2019 | 46 |
| 2020 | 47 |
| 2021 | 51 |
| 2022 | 51 |
| 2023 | 51 |
| 2024 | 51 |
| 2025 | 51 |
| **Total choices** | **428** |

[The reproduced inventory](inventory.json) lists the exact years for each FBI location slug. The app excludes `united-states` and entries whose `nibrs` field compares equal to zero. It starts at the metadata's `publication-year` of 2025 and counts back to the later of the location's `initial-year` and the app minimum of 1985. It skips each `no-data-years` entry. Alabama, Colorado, and Illinois are the only locations with explicit gaps. All their gap years precede 2017. This replaces the lookup-based ceiling in the [earlier storage assessment][previous], not the earlier archive tests. The `publication-year` field is a selector bound, not an archive release date. The last publication before January 2017 and historical revisions remain unverified.

## Archive size

No unsigned size inventory for the Arrest Master File or the jurisdiction-year NIBRS incident ZIPs was found in the reviewed FBI documentation. The [participation inventory][participation], [master file index][masters], [download resources][download-resources], and [arrest resources][arrest-resources] contain no archive sizes. The [Additional Datasets index][additional] does advertise sizes for eight different products. For example, it lists 175 KB for Uniform Crime Reporting Program Participation Data and 11 KB for U.S. Territory Data. Neither size describes the arrest or incident archives. No linked file was opened.

The [prior 2024 tests][tests] remain the only measured size evidence: 39,597,251 bytes for the national Arrest Master File from a range header, and 1,830,410 bytes for the verified Vermont incident ZIP. The full collection size and the size of its largest ZIP remain unknown. The 428 incident choices and nine national arrest labels do not justify extrapolating either size or concluding that ordinary Git storage is infeasible. Seek a publisher-issued archive manifest with sizes. If no unsigned manifest is available and broader size checks are necessary, obtain explicit authorization before any additional signed-link test. Q-019 covers only the two previous tests.

## Requests and checks

| Unsigned FBI request | Start time (UTC) | Reply | Saved evidence |
|---|---|---|---|
| [Participation inventory][participation] | 2026-12-03 20:28:44.444843 | HTTP 200, 7,164 bytes, JSON | [Body](participation.body) and [receipt](receipt.json) |
| [Additional Datasets index][additional] | 2026-12-03 20:29:26.900924 | HTTP 200, 10,024 bytes, JSON | [Body](additional-datasets.body) and [receipt](additional-datasets-receipt.json) |

The [request program](fetch_participation.py) reused the [FBI Privacy Policy and Crime Data Explorer robots evidence][prior-requests] after checking the saved hashes. The FBI policy permits copying its unattributed public information without implying endorsement. The retained Crime Data Explorer robots reply was HTTP 403, which sets no robots rule under Q-002. Neither request used an API key, a signed URL, or the download broker. No redirect was followed. No ZIP or other data file was requested. Both bodies were saved unchanged. The credential scan found no matches, so no quarantine or redaction was needed.

[Offline validation](validate_inventory.py) matched the two saved response hashes, lengths and receipts. It checked retained application and catalog hashes, the selector code, jurisdiction-year counts, and the separate catalog's size fields. It also scanned this directory's artifacts for the configured credential patterns. The validator output matched `inventory.json` byte for byte. This does not verify live archive availability, arrest counts, agency coverage, or collection capacity.

[participation]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/participation.json
[additional]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/downloads/downloads.json
[page-bundle]: https://cde.ucr.cjis.gov/LATEST/webapp/896.53d4deb73b029339.js
[masters]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/downloads/masters.json
[download-resources]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/resources/downloads.json
[arrest-resources]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/resources/arrest.json
[prior-requests]: ../research_20261203T022819Z-35c5d659_26c5d9302160/requests.jsonl
[previous]: ../research_20261203T193537Z-9fe6a610_b68a704a5bb7/supplement.md
[tests]: ../research_20261203T193537Z-9fe6a610_dedc04fa9170/supplement.md
