# Q-010: CDC WONDER browser access-test results

## Outcome

All three requested test exports succeeded through the CDC WONDER web interface. One county-year observation was returned in each export: Los Angeles County, California, residence FIPS `06037`, year of death `2019`. All population groups remained combined.

Source: [Multiple Cause of Death, 2018–2024, Single Race](https://wonder.cdc.gov/mcd-icd10-expanded.html), current final data. Each original export's suggested citation identifies the release as 2026. The session-free public form address is `https://wonder.cdc.gov/controller/datarequest/D157`.

| Original file | Deaths | Population | Crude rate per 100,000 | 95% confidence interval | Bytes |
|---|---:|---:|---:|---:|---:|
| `heroin_overdose_los_angeles_2019.tsv` | 237 | 10,039,107 | 2.4 | 2.1–2.7 | 5,723 |
| `alcohol_induced_los_angeles_2019.tsv` | 1,261 | 10,039,107 | 12.6 | 11.9–13.3 | 5,367 |
| `suicide_los_angeles_2019.tsv` | 865 | 10,039,107 | 8.6 | 8.0–9.2 | 5,318 |

These are unsuppressed values exactly as exported by CDC. Original files retain query parameters, suggested citation, caveats, public documentation links and available flags. Their bytes were copied unchanged from completed browser downloads.

## Exact cause selections

### Heroin-involved drug overdose

Underlying cause: the four published Drug/Alcohol Induced Cause categories for drug poisoning:

- Unintentional: `X40–X44`, form category `D1`.
- Suicide: `X60–X64`, form category `D2`.
- Homicide: `X85`, form category `D3`.
- Undetermined intent: `Y10–Y14`, form category `D4`.

Multiple cause: `T40.1 (Heroin)`, entered in the first MCD ICD-10 selection field. The second AND field was empty. The result is heroin-involved overdose, not the total for all drug types. Heroin was selected only as the single drug-type access-test input requested in Q-010.

### Alcohol-induced deaths

Underlying cause: the published **Alcohol-induced causes** category, form value `A` in Drug/Alcohol Induced Causes. The heroin selection was cleared; both MCD ICD-10 entry fields were empty. No custom reconstruction of CDC's category was used.

### Suicide deaths

Underlying cause: **Injury Intent: Suicide**, form value `2`, with all injury mechanisms selected. The prior Drug/Alcohol selection was reset to all causes. Both MCD ICD-10 entry fields remained empty. No custom cause-code list was substituted for the published category.

## Other request settings

Group by County and Year; no other grouping. All ages, sexes, Hispanic origins, race groups, education levels, urbanization categories, weekdays, autopsy values and places of death remained selected. The measure fields returned deaths, population, crude rate and its 95% confidence interval. Show Totals and Show Suppressed Values were enabled. Show Zero Values was disabled. Rate precision was one decimal place and rates were per 100,000.

Each export has one observation followed by two publisher-generated total rows. Exclude rows whose `Notes` value is `Total` when importing observations. Preserve the originals, including those totals and the textual metadata after the data block.

## Browser provenance

The public agreement was captured before the **I Agree** action. Existing Q-005 authorization was used; no new approval was requested. The action timestamp, recorded immediately before the click, was `2026-12-03T00:24:23.979Z`. The request form opened successfully after acceptance.

| Test | Submit initiated UTC | Result observed UTC | Download completed UTC | Publisher query date, literal |
|---|---|---|---|---|
| Heroin-involved overdose | 2026-12-03T00:27:06.581Z | 2026-12-03T00:27:16.611Z | 2026-12-03T00:27:23.752Z | Dec 3, 2026 12:27:07 AM |
| Alcohol-induced | 2026-12-03T00:27:55.222Z | 2026-12-03T00:28:02.893Z | 2026-12-03T00:28:12.628Z | Dec 3, 2026 12:27:56 AM |
| Suicide | 2026-12-03T00:28:30.330Z | 2026-12-03T00:28:35.945Z | 2026-12-03T00:28:58.963Z | Dec 3, 2026 12:28:31 AM |

The publisher query-date strings contain no timezone. UTC values above are independently recorded browser action/observation times. No account sign-in or credential was used. No cookies, session URLs or browser account details are included.

## Public documentation and study-period coverage

The [mortality index](https://wonder.cdc.gov/mcd.html) was captured in the browser at `2026-12-03T00:30:03.614Z`. It lists:

| Required period | Listed source covering it | Publisher status |
|---|---|---|
| 2017 | Multiple Cause of Death, 1999–2020, bridged race | Current final |
| 2018–2024 | Multiple Cause of Death, 2018–2024, single race | Current final |
| 2025 | Provisional Multiple Cause of Death, 2018–Last Week | Provisional |

The older final database also overlaps 2018–2020. The 2019 tests used the single-race final database. Only that one year was queried. The table records documented release availability; it does not establish returned coverage for every study year or choose a rule for combining overlapping releases.

The [general data-use page](https://wonder.cdc.gov/datause.html) was captured at `2026-12-03T00:30:09.136Z`. Both public pages were readable. The dataset-specific agreement text captured before acceptance is preserved separately. Public index and general-policy page captures were refreshed after the three test downloads; they were also reviewed earlier during the Q-005 documentation review.

## Status implications

Q-010's request for three owner-supplied exports is fulfilled by this external browser evidence. Validate hashes, register the files and close that question. Q-005 authorization remains in force.

The droplet's earlier eight HTTP 403 responses remain valid evidence of failure in that environment. This test does not demonstrate unattended droplet access, a repeatable production collector, complete 2017–2025 coverage, or handling of suppressed cells. None of the three observations was suppressed; no suppressed count was reconstructed and no extra cells were queried to infer one. Show Zero Values was off, so absence in a future extraction must not be interpreted automatically as zero.

Retain the provided source notices during reuse. Record remaining technical tasks in `STATUS.md` and the access record. They do not reopen the owner's already-recorded approval.
