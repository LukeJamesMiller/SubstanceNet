# Row 46 — FBI Crime Data Explorer storage assessment

This is an offline supplement to the [row 46 record][record] and the [Q-019 tests][tests]. It distinguishes selector options from files the FBI served. No source, broker, storage or publication requests ran.

## File-year and jurisdiction inventory

| Product | Selectable labels or possible jurisdiction-years | Object evidence | Known ZIP bytes |
|---|---|---|---:|
| National Arrest Master File (`asr`) | 41 annual labels, 1985–2025. Nine labels fall within 2017–2025. The selector is national, not one file per state or agency. | One 2024 file passed the range-header test. Its body and agency roster were not verified. The other eight in-scope labels have neither a verified object nor a size. | 39,597,251 for 2024 |
| National Incident-Based Reporting System (NIBRS) incident archive by jurisdiction | Exact selectable jurisdictions and jurisdiction-years are unknown. The file-path lookup has 58 codes. Across nine years this gives a lookup-only grid of up to 522 ordinary path combinations, not a published inventory. | Vermont 2024 passed the range-header and full ZIP checks. No other incident jurisdiction-year was verified. | 1,830,410 for Vermont 2024 |
| National NIBRS flat file (`nibrs`), separately labeled master-file route | 35 annual labels, 1991–2025. Nine fall within 2017–2025. | No file or size from this separate family was verified. Do not add its labels to the state-file preservation count or assume equivalence. | Not stated |

The [FBI master-file index][masters-source] and the [retained index][masters-copy] give the annual ranges. The [saved page bundle][pages-copy] shows that the Arrest Master File selector generates one choice per integer year between `minYear` and `maxYear`. No annual file date or version history follows from those labels. The latest release dated before January 2017 remains unidentified. The counts above exclude any such baseline release and do not count year-to-date items as separate historical releases.

The incident selector is different. The [page bundle][pages-copy] reads the FBI’s [participation inventory][participation] to populate its jurisdiction list. It excludes `united-states` and locations with `nibrs` equal to zero. For each remaining jurisdiction, it iterates from `publication-year` down to the later of the jurisdiction’s `initial-year` and the application’s minimum year. It omits each entry in `no-data-years`. The participation response was not retained with the row 46 evidence. The annual master-file bounds do not supply these missing values.

The [sanitized main bundle][main-copy] provides the `getState` lookup used to form incident download paths. It returns 50 state codes and `DC`, plus `AS` (American Samoa), `GM` (Guam), `MP` (Mariana Islands), `PR` (Puerto Rico), and `VI` (US Virgin Islands). It also contains `CZ` (Canal Zone) and `OT` (Other). These last two entries are lookup categories, not evidence of current files. The nine-year grid is 459 combinations for the states and DC, or 504 if all five territory codes are included. The 522 figure includes both extra lookup categories. These figures are ceilings under the saved lookup and file-path rule, not counts of available files. The lookup code `GM` is recorded as the application publishes it. No complete incident geography or drug-reporting coverage can be inferred from this lookup.

## Known and unknown size

The [2024 receipts][receipts] and sanitized [arrest][arrest-broker] and [incident][incident-broker] broker responses identify two different objects. The FBI storage `Content-Range` totals are ZIP sizes, not the one-byte range lengths or the broker JSON lengths. The Vermont ZIP on disk matches its advertised range size, SHA-256 and all 48 member CRCs. The Arrest Master File size is based on headers only.

Known bytes total **41,427,661** for the two tested objects. The largest known file is **39,597,251 bytes**. Neither number is the size of the collection. The collection total and its largest single ZIP are unknown. A Vermont file is not a national size proxy. The known objects alone do not show that ordinary Git storage is infeasible. No storage ruling is requested on this evidence.

## What to measure before deciding storage

Obtain the public participation inventory on a separately authorized technical follow-up under the source access rules. Save its receipt and enumerate the actual in-scope locations and years using the rule above. Identify the last release published before January 2017 for each product, if one exists. Check for published sizes and whether the inventory identifies distinct revisions. If sizes are not published, further signed broker and object tests need authorization covering that inventory. Q-019 covers only the two previous tests. Keep signed queries in memory and record only the approved public provenance. No bulk transfer belongs in access testing.

If size proves too large, compare these options using the measured inventory:

- **Public GitHub Release assets instead of Git history.** Preserve every selected original ZIP byte for byte. Keep source and asset addresses, hashes, byte counts and provenance in Git. Group by product and year. Check live platform limits before publication; split an oversized object losslessly only if necessary and keep a parts manifest and reassembly program. This loses no source records. It requires storage approval for row 46; prior approvals for other rows do not apply.
- **Preserve the Arrest Master File but omit the incident extension.** This keeps the nine advertised annual arrest choices available for selection, plus a qualifying baseline if identified. It drops the separate jurisdiction-year incident files and removes incident-level drug type, quantity and unit records from this source. The number of incident files omitted cannot yet be stated.
- **Publish aggregates instead of incident originals.** Summaries would lose incidents, property-level joins, and original quantities, units and reporting markers. County summaries would additionally require decisions about agency-to-county attribution. This is not byte-preserving and would require an explicit exception and separate construction rulings.
- **Leave this source out.** This removes the agency-level arrest series and the incident extension. A national estimate is not an agency-level substitute.

## Reproduction and checks

Run `python3 access_test/row_46/research_20261203T193537Z-9fe6a610_b68a704a5bb7/assess_storage.py` at the repository root. The [program](assess_storage.py) reads only retained files and prints [assessment.json](assessment.json). The results were reproduced byte for byte. The program verified the master index and page-bundle hashes against their receipts, the sanitized main bundle against its redaction manifest, the expected selector fragments, unique lookup codes, the 2024 sanitized broker payloads and their destination range receipts, and the Vermont ZIP length, SHA-256 and member CRCs. A separate check matched the reported figures to the output, resolved eight local reference links, and found no trailing whitespace or matching credential patterns in the three new artifacts. The offline checks did not establish live file availability, reporting coverage, historical release dates or platform capacity.

[record]: ../research_20261203T022819Z-35c5d659_26c5d9302160/record.md
[tests]: ../research_20261203T193537Z-9fe6a610_dedc04fa9170/supplement.md
[masters-source]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/downloads/masters.json
[masters-copy]: ../research_20261203T022819Z-35c5d659_26c5d9302160/masters.body
[pages-copy]: ../research_20261203T022819Z-35c5d659_26c5d9302160/pages-js.body
[main-copy]: ../research_20261203T022819Z-35c5d659_26c5d9302160/webapp-js.sanitized.js
[participation]: https://cde.ucr.cjis.gov/LATEST/webapp/assets/JSON/participation.json
[receipts]: ../research_20261203T193537Z-9fe6a610_dedc04fa9170/receipts.jsonl
[arrest-broker]: ../research_20261203T193537Z-9fe6a610_dedc04fa9170/arrest-broker.sanitized.json
[incident-broker]: ../research_20261203T193537Z-9fe6a610_dedc04fa9170/incident-broker.sanitized.json
