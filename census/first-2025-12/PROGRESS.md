# Census progress

**Census: running** · Run `20261213T174700Z-census-936e0976` · Updated 2026-12-13T17:48:05.430726+00:00

| Stage | State | Completed / total |
|---|---|---|
| A — Inventory | running | 53 / 55 sources |
| B — Native metadata | waiting | 0 / 54 data sources |
| C — Relationships and catalog | waiting |  |
| D — Source contributions | waiting |  |
| E — Storage estimates | waiting |  |
| F — Snapshots and dispositions | waiting |  |

**Agent:** watching; Verified stage C correction committed for rows 0; 0 selected sources still need work.

**Current task:** acquisition inventory: 2 sources active; 0 queued; 0 unresolved failures. Agent review waits for a new actionable issue.

**Tasks:** 1/1 complete; 0 active; 0 failed; 0 queued or blocked.

**Metadata:** 0 / 54 data sources; 0 / 26,490 applicable artifacts.

**Measurements:** Measurement groups are not planned yet.

**Attention:** 0 active issues; 1 unanswered questions. Q-051

**Capacity:** 2 active / 8 admitted; RAM 0.17 GiB; unreserved 4.31 GiB; idle: No independent ready jobs remain; unresolved work is with the agent or its recorded dependency.

Run cost $0.0477; model calls 8. GitHub published; last confirmed 2026-12-13T17:47:59.986762+00:00.

## Workers

| Worker | Operation | Current file/source | Work completed / total |
|---|---|---|---|
| A-41 | acquisition inventory | ACS 5-year county tables | work count not yet reported; update 11s ago |
| A-50 | acquisition inventory | LEHD origin-destination files | work count not yet reported; update 7s ago |

## Failures and repairs

Agent action: watching; Verified stage C correction committed for rows 0; 0 selected sources still need work..

| Issue | Affected work | Next action |
|---|---|---|
| — | No active failure recorded | Independent work continues |

## Source progress

| Row | Source | Inventory | Metadata | State |
|---:|---|---|---|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | complete | pending | inventoried |
| 2 | Census county population estimates | complete | pending | inventoried |
| 3 | OMB metropolitan and micropolitan delineation files | complete | pending | inventoried |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | complete | pending | inventoried |
| 5 | HUD Continuum of Care boundary files | complete | pending | inventoried |
| 6 | Census Gazetteer county file | complete | pending | inventoried |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | complete | pending | inventoried |
| 8 | HIDTA county designations | complete | pending | inventoried |
| 9 | CDC WONDER multiple cause of death | complete | pending | inventoried |
| 10 | CDC provisional county overdose counts | complete | pending | inventoried |
| 11 | NCHS model-based county overdose rates | complete | pending | inventoried |
| 12 | CDC provisional overdose counts by drug class | complete | pending | inventoried |
| 13 | NCHS provisional COVID-19 deaths by county | complete | pending | inventoried |
| 14 | CDC opioid dispensing rates | complete | pending | inventoried |
| 15 | CDC buprenorphine and naloxone dispensing rates | complete | pending | inventoried |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | complete | pending | inventoried |
| 17 | CMS Medicaid opioid prescribing rates by geography | complete | pending | inventoried |
| 18 | CMS Medicare Part D prescribers | complete | pending | inventoried |
| 21 | DEA NFLIS-Drug public data | complete | pending | inventoried |
| 22 | DEA ARCOS retail drug summary reports | complete | pending | inventoried |
| 23 | CBP nationwide drug seizures | complete | pending | inventoried |
| 24 | CDC AtlasPlus | complete | pending | inventoried |
| 26 | CMS NPPES provider registry | complete | pending | inventoried |
| 27 | HRSA shortage area designations | complete | pending | inventoried |
| 28 | HRSA health center sites | complete | pending | inventoried |
| 29 | CMS Provider of Services file | complete | pending | inventoried |
| 32 | CDC PLACES | complete | pending | inventoried |
| 33 | Census Small Area Health Insurance Estimates | complete | pending | inventoried |
| 34 | BLS Local Area Unemployment Statistics | complete | pending | inventoried |
| 35 | BLS Quarterly Census of Employment and Wages | complete | pending | inventoried |
| 36 | BEA county personal income | complete | pending | inventoried |
| 37 | Census Small Area Income and Poverty Estimates | complete | pending | inventoried |
| 38 | Census County Business Patterns | complete | pending | inventoried |
| 39 | Census SNAP recipient estimates | complete | pending | inventoried |
| 40 | HUD Fair Market Rents | complete | pending | inventoried |
| 41 | FHFA House Price Index | complete | pending | inventoried |
| 42 | Census Building Permits Survey | complete | pending | inventoried |
| 43 | HUD Comprehensive Housing Affordability Strategy | complete | pending | inventoried |
| 44 | HUD Point-in-Time counts | complete | pending | inventoried |
| 45 | Eviction Lab | complete | pending | inventoried |
| 46 | FBI Crime Data Explorer | complete | pending | inventoried |
| 47 | ACS 5-year county tables | pending | pending | running |
| 48 | CDC Social Vulnerability Index | complete | pending | inventoried |
| 49 | USDA rural-urban continuum codes | complete | pending | inventoried |
| 50 | FCC broadband data | complete | pending | inventoried |
| 51 | MIT Election Lab county presidential returns | complete | pending | inventoried |
| 52 | Joint Economic Committee social capital index | complete | pending | inventoried |
| 53 | Opportunity Insights Social Capital Atlas | complete | pending | inventoried |
| 54 | Census county adjacency file | complete | pending | inventoried |
| 55 | ACS county-to-county commuting flows | complete | pending | inventoried |
| 56 | LEHD origin-destination files | pending | pending | running |
| 57 | IRS county-to-county migration | complete | pending | inventoried |
| 58 | ACS county-to-county migration flows | complete | pending | inventoried |
| 59 | FHWA National Highway System | complete | pending | inventoried |
| 61 | NOAA county climate series (nClimDiv) | complete | pending | inventoried |

## Questions and live controls

- Q-051

Instructions: in_effect.

Control revision: `01c5b5e9e7d01d9b9c1ca80a3738f07164283b1708b6c0c5f19c9cc82687678b`; applied: `01c5b5e9e7d01d9b9c1ca80a3738f07164283b1708b6c0c5f19c9cc82687678b`; pending application: False.

| Effective control | Value |
|---|---|
| action | run |
| budget_usd | 20.0 |
| controls_seconds | 15.0 |
| github_seconds | 300.0 |
| max_model_calls | unknown |
| max_probes | 0 |
| max_repair_packets | unknown |
| max_workers | 8 |
| metadata_max_mib | 0.0 |
| probe_minutes | 0.0 |
| probe_read_mib | 0.0 |
| profile_read_gib | 0.0 |
| project_budget_usd | 650.0 |
| reasoning_effort | low |
| repair_max_input_bytes | 120000 |
| repair_max_output_tokens | 5000 |
| repair_minutes | unknown |
| repair_request_seconds | 120.0 |
| repair_shell_seconds | 120.0 |
| reserve_gb | 5.0 |
| sample_bytes | 2097152 |
| sample_rows | 1000 |
| shell_seconds | 30.0 |
| worker_stall_seconds | 300.0 |
| workers | auto |

## Findings

The final report for this run is not yet complete. [Available source summary](OVERVIEW.json) · [Metadata checkpoint](METADATA_CHECKPOINT.md)

Stage counts describe completed work items; they are not an elapsed-time percentage.
