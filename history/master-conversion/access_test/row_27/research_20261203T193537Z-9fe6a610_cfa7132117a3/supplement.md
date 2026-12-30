# Row 27: HRSA shortage area designations — Q-016 follow-up

**Result: Ready for the two dated workbook routes.** Separate signed-out requests returned valid October 2024 primary care and mental health workbooks. No key, sign-in, form submission, payment, or manual step was needed. The tests do not establish access to earlier notice workbooks, 2025 files, current daily tables, or component geometries.

This supplement updates the [row 27 access record](../research_20261203T022819Z-35c5d659_5e9d2f028225/record.md). The earlier record retains the route inventory, notice dates, prior request failures, and terms provenance.

## Authority, terms and automated access

- **Share-alike.** [Q-016](../../../QUESTIONS.md#q-016-ruled) authorizes applying the [HRSA Data Warehouse license](https://healthdata.gov/d/b9j7-b9an) to these files and complying with its share-alike condition where applicable. The [HHS catalog receipt](../research_20261203T022819Z-35c5d659_5e9d2f028225/requests/hhs-catalog.json) identifies the warehouse's Open Database License 1.0. The direct [HRSA listing](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) does not state a separate file-level license. The unread HHS and HRSA policy leads remain documentation gaps.
- [ODbL 1.0 text](../../row_09/evidence/odc-plain.txt), [receipt](../../row_09/evidence/odc-plain.txt.json), retrieved at `2026-12-02T23:06:14+00:00` from `https://opendatacommons.org/licenses/odbl/odbl-10.txt`, SHA-256 `607680718977f6f6c9607972afd98f208573f19251315ed1362a8589b51beaf5`. Section 4.4(a) says: “Any Derivative Database that You Publicly Use must be only under the terms of: i. This License; ii. A later version of this License similar in spirit to this License; or iii. A compatible license.” The [license and source notice](ODbL-NOTICE.md) accompanies the untouched files. Preserve the notice and original source notices in publication.
- **Automated access.** The [saved robots file](../research_20261203T022819Z-35c5d659_5e9d2f028225/evidence/robots-data.hrsa.gov.body) from `https://data.hrsa.gov/robots.txt` lists specific agents under `Disallow: /`. It has no matching group for `SubstanceNet-collector` and no wildcard group. The [receipt](../research_20261203T022819Z-35c5d659_5e9d2f028225/requests/robots-data.hrsa.gov.json) records HTTP 200 on `2026-12-03T03:02:54+00:00` and SHA-256 `3324f8def6f140f8519dac872e18b5d58a1cf7a35d7aeadb628367c06c2c8732`. The test program verified the existing receipt, hash and rules for each address. No rate limit on these two workbook requests is stated in the reviewed documentation or robots rules. No policy pages were refetched.

## Separate data tests

Both are original XLSX responses from the [HRSA Federal Register Notice listing](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn), retrieved by [the test program](test_workbooks.py). Each is below the 10 MB cap. Each retained body matches its receipt and HTTP Content-Length.

| Product and exact GET address | Retrieval (UTC) and HTTP result | Size and SHA-256 | Original and receipt |
|---|---|---|---|
| [Primary care](https://data.hrsa.gov/DataDownload/FRN/D_BCD_HPSA_H1_FederalRegister.xlsx) | `2026-12-03T19:36:51+00:00`, HTTP 200 | 290,757 bytes; `1a071d00c97335412a92b30d33f0da9d7f241dcdbfec2ddcfcef8f101064e9bb` | [XLSX](primary-care.xlsx), [receipt](primary-care-receipt.json) |
| [Mental health](https://data.hrsa.gov/DataDownload/FRN/F_BCD_HPSA_H7_FederalRegister.xlsx) | `2026-12-03T19:36:51+00:00`, HTTP 200 | 286,220 bytes; `7fe1868c275712cb71e4782ee3d927bf59cce2703ab28a54cd4962c7229dc4a4` | [XLSX](mental-health.xlsx), [receipt](mental-health-receipt.json) |

## Geographic and temporal facts established by this test

The [primary care workbook](https://data.hrsa.gov/DataDownload/FRN/D_BCD_HPSA_H1_FederalRegister.xlsx) has one sheet, `D_BCD_HPSA_H1_FederalRegister`. All 7,687 data rows say `Primary Care`. There are 4,402 facility, 1,216 geographic area, and 2,069 population group rows. There are 2,978 distinct published state–county label pairs.

The [mental health workbook](https://data.hrsa.gov/DataDownload/FRN/F_BCD_HPSA_H7_FederalRegister.xlsx) has one sheet, `F_BCD_HPSA_H7_FederalRegister`. All 7,690 data rows say `Mental Health`. There are 4,465 facility, 2,060 geographic area, and 1,165 population group rows. There are 3,140 distinct published state–county label pairs.

Both workbooks have five fields: `State`, `County`, `HPSA Discipline`, `HPSA Type`, and `HPSA Name`. They use county labels rather than county FIPS, and do not contain a unique HPSA ID, component geography codes, status column, or county boundary vintage. Designation type and designation name values include leading spaces. The test preserved those spaces. The same county label can have multiple designation rows. A row does not necessarily cover a whole county. Label-pair counts are not counts of all counties or a deduplicated inventory of designations. No geographic attribution was applied.

Both workbooks contain observations for all 50 states, the District of Columbia, American Samoa (`AS`), Guam (`GU`), the Northern Mariana Islands (`MP`), Puerto Rico (`PR`), the U.S. Virgin Islands (`VI`), the Federated States of Micronesia (`FM`), the Marshall Islands (`MH`), and Palau (`PW`). The [check results](check_results.txt) record row counts by published jurisdiction code. Neither workbook contains a blank or whitespace-only cell or an exact duplicate row. Disclosure suppression rules are not stated on the [listing](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn). The observed lack of blanks does not establish a suppression policy.

The [HRSA listing](https://data.hrsa.gov/topics/health-workforce/shortage-areas/frn) says the files show designations or proposed withdrawals as of October 15, 2024. The [Federal Register notice](https://www.federalregister.gov/documents/2024/11/05/2024-25624/lists-of-designated-primary-medical-care-mental-health-and-dental-health-professional-shortage-areas) was published November 5, 2024 and superseded the July 2024 publication. The workbooks have no separate row-level date or status in the tested tabular schema. The web server's October 23 timestamps are modification headers, not period labels. The measured test files total 576,977 bytes; the largest is 290,757 bytes. The full period's size and largest file are not established by these samples.

## Checks and remaining work

[Offline validation](validate_workbooks.py) checked each response against its receipt and the applicable robots hash. It checked ZIP member integrity, the sheet name, five-column layout, data row count, discipline, designation types, and jurisdiction labels. It found zero detected credential indicators in either archive or its members. It also verified the original ODbL text digest and adjacent notice links. See the [actual output](check_results.txt). This was a source-only check and did not certify the repository-wide access inventory or questions.

No further owner action is needed for these tests. The [earlier record](../research_20261203T022819Z-35c5d659_5e9d2f028225/record.md) records 10 matching in-period Federal Register notices plus one matching preceding notice. The other workbooks' availability, county boundary vintages, status granularity, history retention, and 2025 coverage remain unverified. If selected, verify dated official editions and distinguish notice listings from daily refresh files and geometry. Do not use the current snapshot as historical coverage. The completed tests do not start collection.
