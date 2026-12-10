# HUD Point-in-Time counts: first collection

**Complete with limitations.** All 3,486 registered local reports for 2017–2025 have reconstructed tables. The 14 missing addresses were candidates inferred from annual Continuum of Care boundaries, not confirmed publications. A 404 is not evidence that a count was zero or that a report never existed. The authorized local-report route has no remaining untried address in that inventory.

| HUD edition | Roster candidates | Reports parsed | Printed table rows | Measure cells | Candidate codes returning HTTP 404 |
|---|---:|---:|---:|---:|---|
| 2017 | 396 | 394 | 17730 | 70920 | AR-504, MA-599 |
| 2018 | 393 | 392 | 17640 | 70560 | MA-51X |
| 2019 | 394 | 392 | 17640 | 70560 | AR-504, MA-51X |
| 2020 | 384 | 384 | 17280 | 69120 | none |
| 2021 | 385 | 385 | 17325 | 69300 | none |
| 2022 | 386 | 384 | 17664 | 70656 | NH-50x, ZZ-999 |
| 2023 | 387 | 385 | 20790 | 83160 | AS-500, MP-500 |
| 2024 | 387 | 384 | 22272 | 89088 | AL-508, AS-500, MP-500 |
| 2025 | 388 | 386 | 18914 | 75656 | AS-500, MP-500 |
| **Total** | **3,500** | **3,486** | **167,255** | **669,020** | **14 addresses** |

The [offline reconciliation](reconcile.py) joins the roster to the [snapshot manifest](../../snapshots/first-2025-12/row_44/manifest.json), original sidecars, saved reconstruction counts and [failure record](../../snapshots/first-2025-12/row_44/local-report-failures.json). District of Columbia summary and subgroup counts occupy separate tables. A report's edition selects the layout; its printed count date identifies the single night measured. Neither a Continuum of Care nor its count is assigned to a county here.

HUD waived the unsheltered count requirement in 2021. The tables retain blanks, excluded breakdowns, 2022 carryover notes and differences in shelter definitions. They do not infer counts from neighboring jurisdictions or sum overlapping subgroups. HUD announced the 2016 predecessor, but its local data were not verified. The official roster selector and predecessor landing page returned HTTP 404 in the [historical investigation](../../access_test/row_44/research_20261203T193537Z-9fe6a610_719f8fe08b74/supplement.md). No working alternate link for a missing report is established. A future verified attachment can extend coverage; no repeat requests or owner action are due.
