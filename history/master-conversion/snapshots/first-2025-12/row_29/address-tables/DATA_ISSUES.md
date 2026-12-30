# CMS Provider of Services: Q4 2025 data issues

Source: Centers for Medicare & Medicaid Services (CMS). SubstanceNet derived these tables locally. CMS does not endorse these outputs.

Each table covers the CMS catalog interval October 1 through December 31, 2025. That interval labels the extract. It is not evidence that every facility operated throughout the quarter. The products cover different provider types. Clinical Laboratories (CLIA) records describe labs, not interchangeable hospital records. The Internet Quality Improvement and Evaluation System (iQIES) methodology restricts records to active providers or providers with termination expiration dates after January 1, 2000. The Quality Improvement and Evaluation System (QIES) publishes hospital and other provider records. Do not interpret the 807,093 rows as 807,093 distinct physical locations. Cross-product overlaps and address co-location were not tested.

| Issue or count | QIES | iQIES | CLIA |
| --- | ---: | ---: | ---: |
| Provider or laboratory rows | 77,522 | 58,001 | 671,570 |
| Native source fields | 473 | 130 | 103 |
| Source data cells | 36,667,906 | 7,540,130 | 69,171,710 |
| Empty source cells | 32,008,360 | 0 | 29,239,751 |
| Exact `Not Applicable` cells | 0 | 3,850,807 | 0 |
| Exact `Not Available` cells | 0 | 572,023 | 0 |
| Blank provider identifiers | 0 | 0 | 0 |
| Repeated nonblank provider identifiers within each product | 0 | 0 | 0 |
| Provider identifiers beginning with `0` | 10,114 | 7,779 | 116,646 |
| Blank primary street | 144 | 0 | 10 |
| Blank city | 0 | 0 | 194 |
| Blank state label | 0 | 0 | 0 |
| Blank ZIP | 270 | 0 | 195 |
| Blank second street line | Field absent | Field absent | 646,937 |
| Both published FIPS components empty | 378 | 0 | 697 |
| Both published FIPS components `Not Available` | 0 | 515 | 0 |
| No three-digit shape for nonblank SSA county field | 7 | 515 | 191 |

No record had all four primary address fields empty. Every nonblank ZIP had five ASCII digits. An acceptable shape does not establish that a code or address is valid. All codes and identifiers are retained as text. County code vintage was not established. The tables contain native FIPS and Social Security Administration (SSA) components, not assigned or combined county identifiers. The 515 iQIES rows have the exact `Not Available` literal in all four FIPS and SSA components, not just in the two FIPS components. The QIES and CLIA exceptions include shorter SSA county strings and nonnumeric literals. [`location_code_audit.json`](location_code_audit.json) retains literal counts. Do not pad, substitute, or merge FIPS and SSA fields in the parser.

Labels outside the 50 states and District of Columbia were retained. QIES contains `AS` (3), `CN` (263), `GU` (13), `MP` (11), `MX` (7), `PR` (304), and `VI` (15). iQIES contains `GU` (10), `MP` (5), `PR` (157), and `VI` (18). CLIA contains `AS` (4), `CN` (1), `FN` (194), `GU` (120), `MP` (45), `PR` (2,482), and `VI` (160). No territorial or nonstandard label was mapped or excluded.

The saved CMS documentation does not identify a disclosure suppression rule or marker for these files. An exact candidate-text scan for `suppressed`, `suppressed by source`, `withheld` and `redacted` matched zero cells in all three originals. This is not proof that every CMS omission was identified. The address tables have no generated suppression flags. Empty cells, `Not Applicable`, and `Not Available` are distinct source values. CMS iQIES methodology distinguishes a data element not applicable to the provider type from an applicable element with no available data. None of these cases was reclassified as disclosure suppression.

Only these three published Q4 2025 originals were used. Earlier quarters, predecessor releases, catalog coverage gaps and the ambiguous Q1 2025 QIES inventory are outside this parsing batch. This work does not complete row 29 collection.
