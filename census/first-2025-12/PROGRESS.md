# Census progress

**Census: running** · Run `20261213T174700Z-census-936e0976` · Updated 2026-12-13T18:02:26.754861+00:00

| Stage | State | Completed / total |
|---|---|---|
| A — Inventory | complete | 55 / 55 sources |
| B — Native metadata | complete | 54 / 54 data sources |
| C — Relationships and catalog | running | 0 / 1 tasks |
| D — Source contributions | waiting |  |
| E — Storage estimates | waiting |  |
| F — Snapshots and dispositions | waiting |  |

**Agent:** reviewing; Agent reviewing phase:prepare_analysis; target repair-04f26db7779da623ec7c-attempt-9b918c7ef5

**Current task:** source contribution: Assessing source contribution and recorded coverage

**Tasks:** 1/2 complete; 1 active; 0 failed; 0 queued or blocked.

**Metadata:** 54 / 54 data sources; 66,605 / 66,605 applicable artifacts.

**Measurements:** Measurement groups are not planned yet.

**Attention:** 0 active issues; 1 unanswered questions. Q-051

**Capacity:** 1 active / 8 admitted; RAM 0.69 GiB; unreserved 4.77 GiB; idle: All currently ready independent jobs are running.

Run cost $0.5741; model calls 51. GitHub published; last confirmed 2026-12-13T18:02:26.561917+00:00.

## Workers

| Worker | Operation | Current file/source | Work completed / total |
|---|---|---|---|
| phase:prepare_analysis | source contribution | Whole collection | 54 / 55 sources; update 359s ago |

## Failures and repairs

Agent action: reviewing; Agent reviewing phase:prepare_analysis; target repair-04f26db7779da623ec7c-attempt-9b918c7ef5.

| Issue | Affected work | Next action |
|---|---|---|
| — | No active failure recorded | Independent work continues |

## Source progress

| Row | Source | Inventory | Metadata | State |
|---:|---|---|---|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | complete | complete | profiled |
| 2 | Census county population estimates | complete | complete | profiled |
| 3 | OMB metropolitan and micropolitan delineation files | complete | complete | profiled |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | complete | complete | profiled |
| 5 | HUD Continuum of Care boundary files | complete | complete | profiled |
| 6 | Census Gazetteer county file | complete | complete | profiled |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | complete | complete | profiled |
| 8 | HIDTA county designations | complete | complete | profiled |
| 9 | CDC WONDER multiple cause of death | complete | complete | profiled |
| 10 | CDC provisional county overdose counts | complete | complete | profiled |
| 11 | NCHS model-based county overdose rates | complete | complete | profiled |
| 12 | CDC provisional overdose counts by drug class | complete | complete | profiled |
| 13 | NCHS provisional COVID-19 deaths by county | complete | complete | profiled |
| 14 | CDC opioid dispensing rates | complete | complete | profiled |
| 15 | CDC buprenorphine and naloxone dispensing rates | complete | complete | profiled |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | complete | complete | profiled |
| 17 | CMS Medicaid opioid prescribing rates by geography | complete | complete | profiled |
| 18 | CMS Medicare Part D prescribers | complete | complete | profiled |
| 21 | DEA NFLIS-Drug public data | complete | complete | profiled |
| 22 | DEA ARCOS retail drug summary reports | complete | complete | profiled |
| 23 | CBP nationwide drug seizures | complete | complete | profiled |
| 24 | CDC AtlasPlus | complete | complete | profiled |
| 26 | CMS NPPES provider registry | complete | complete | profiled |
| 27 | HRSA shortage area designations | complete | complete | profiled |
| 28 | HRSA health center sites | complete | complete | profiled |
| 29 | CMS Provider of Services file | complete | complete | profiled |
| 32 | CDC PLACES | complete | complete | profiled |
| 33 | Census Small Area Health Insurance Estimates | complete | complete | profiled |
| 34 | BLS Local Area Unemployment Statistics | complete | complete | profiled |
| 35 | BLS Quarterly Census of Employment and Wages | complete | complete | profiled |
| 36 | BEA county personal income | complete | complete | profiled |
| 37 | Census Small Area Income and Poverty Estimates | complete | complete | profiled |
| 38 | Census County Business Patterns | complete | complete | profiled |
| 39 | Census SNAP recipient estimates | complete | complete | profiled |
| 40 | HUD Fair Market Rents | complete | complete | profiled |
| 41 | FHFA House Price Index | complete | complete | profiled |
| 42 | Census Building Permits Survey | complete | complete | profiled |
| 43 | HUD Comprehensive Housing Affordability Strategy | complete | complete | profiled |
| 44 | HUD Point-in-Time counts | complete | complete | profiled |
| 45 | Eviction Lab | complete | complete | profiled |
| 46 | FBI Crime Data Explorer | complete | complete | profiled |
| 47 | ACS 5-year county tables | complete | complete | profiled |
| 48 | CDC Social Vulnerability Index | complete | complete | profiled |
| 49 | USDA rural-urban continuum codes | complete | complete | profiled |
| 50 | FCC broadband data | complete | complete | profiled |
| 51 | MIT Election Lab county presidential returns | complete | complete | profiled |
| 52 | Joint Economic Committee social capital index | complete | complete | profiled |
| 53 | Opportunity Insights Social Capital Atlas | complete | complete | profiled |
| 54 | Census county adjacency file | complete | complete | profiled |
| 55 | ACS county-to-county commuting flows | complete | complete | profiled |
| 56 | LEHD origin-destination files | complete | complete | profiled |
| 57 | IRS county-to-county migration | complete | complete | profiled |
| 58 | ACS county-to-county migration flows | complete | complete | profiled |
| 59 | FHWA National Highway System | complete | complete | profiled |
| 61 | NOAA county climate series (nClimDiv) | complete | complete | profiled |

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
