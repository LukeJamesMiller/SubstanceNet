# FBI national Arrest Master File, reporting year 2023

This handoff uses the original `asr-2023.zip` staged by `collectors/fbi_broker_batch.py` in private job `20261210T013227Z-766e1203-bbcdbdf814a0`. The prior job completed the publisher transfer at `2026-12-10T02:57:44.157131+00:00`. This job made no requests. The unsigned broker and checked destination are in the saved receipts. They contain only a withheld-query label, not a signed query. The archive has 40,299,108 bytes and SHA-256 `79cea6fae6afc28e4af3c538fb07fa27a9a2cd6908f4c0e9b1288c9ea300a742`. The `Last-Modified` header is a storage timestamp. The exact original publication date is not known. The two HTTP 403 robots responses are retained under Q-002, not reported as successful robots page downloads.

| Product | Source lines | Agency headers | Monthly headers | Offense details | Parquet bytes |
|---|---:|---:|---:|---:|---:|
| Yearly master | 253,324 | 16,758 | — | 236,566 | 7,119,325 |
| Six-plus-month | 250,493 | 15,855 | — | 234,638 | 6,997,358 |
| Twelve-month | 233,999 | 13,922 | — | 220,077 | 6,574,595 |
| Monthly | 1,413,942 | 16,758 | 188,086 | 1,209,098 | 27,443,053 |

All **2,151,758** lines reconstructed byte for byte from four persisted Parquet tables, including LF and filler. All four member CRCs and the archive checksum passed. The monthly headers span January–December 2023 nationally. The parser validated native agency identifiers, state code text, county field shape, parent record context, offence code shape, and exact native count and slot encodings. Geography remains agency-level. The county field is not FIPS. No recognized numeric suppression marker was present. Reporting qualifiers, zero fields, blank codes and inactive slot bytes remain distinct. The monthly `Occurrences` field differs from the number of populated physical slots by one on 163,617 lines and by two on 10,086 lines. The derived table retains both forms without correction. The four products overlap and are not interchangeable. Agency reporting gaps are not zeros.

Source: Federal Bureau of Investigation, Uniform Crime Reporting Program, Crime Data Explorer. No FBI endorsement is implied.

The [snapshot manifest](../../../snapshots/first-2025-12/row_46/manifest.json) registers the original, sidecar, four derived tables, dictionaries and reconstruction receipts. The staging receipts describe the original transfer, not the current registration state. The parser uses the pinned PyArrow environment and the registered FBI arrest layout companion. `collectors/recover_asr.py` and `collectors/prepare_asr_integration.py` prepare a private package. `python3 -B collectors/import_fbi_arrest_batch.py WORKSPACE 2023` verifies and registers its products without contacting the publisher.
