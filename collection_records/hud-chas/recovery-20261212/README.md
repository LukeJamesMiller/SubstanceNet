# HUD CHAS original recovery

These four official HUD county ZIPs were collected through normal public GET requests after the production Droplet received empty HTTP 202 responses. Their bytes are preserved as ordered delivery parts. Concatenate each original's listed parts to recover its exact ZIP; verify the complete SHA-256 in `manifest.json`.

| Edition | Original bytes | Tables | Counties per table |
|---|---:|---:|---:|
| 2015–2019 | 16,022,868 | 24 | 3,220 |
| 2017–2021 | 18,557,768 | 24 | 3,221 |
| 2018–2022 | 17,640,663 | 24 | 3,222 |
| 2019–2023 | 18,054,059 | 24 | 3,222 |

The original 2015–2019 county GEOIDs use `05000US`; later editions use `0500000US`. Original identifiers remain unchanged. The 2018–2022 publisher ZIP contains all 24 tables but no dictionary workbook. Its profile records that packaging limitation without inventing field definitions.

Each edition has a retrieval receipt and native-reader profile. Exact unsaved retrieval timestamps and headers for the first and third files remain unknown; their file timestamps are explicitly approximate. HTTP 200 and complete-body observations from the acquisition run are retained separately.

Credit: U.S. Department of Housing and Urban Development; U.S. Census Bureau ACS custom tabulations. The GitHub copy is a delivery route for these unchanged publisher originals.
