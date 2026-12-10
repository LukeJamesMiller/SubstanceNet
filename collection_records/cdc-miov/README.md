# Row 11 supplemental CDC county data

The [CDC Mapping Injury, Overdose, and Violence - County table](https://data.cdc.gov/d/psx4-wq38) supplies additional county observations. It does not extend the incumbent [NCHS Drug Poisoning Mortality by County numerical series](https://data.cdc.gov/d/rpvx-m2md), which ends in 2021. Keep the products separate. Do not replace incumbent rates, counts, or uncertainty measures with this supplement.

## Coverage and interpretation

| Native period | `Drug_OD` county records | Non-modeled rates (`Rate_M=0`) | Numeric modeled rates (`Rate_M=1`) | Unstable modeled rates (`Rate_M=1`, `-999`) | `Count` ranges `1-9` / `10-50` |
|---|---:|---:|---:|---:|---:|
| 2022 calendar year | 3,141 | 1,721 | 1,325 | 95 | 1,409 / 11 |
| 2023 calendar year | 3,141 | 1,708 | 1,333 | 100 | 1,424 / 9 |
| 2024 calendar year | 3,141 | 1,590 | 1,422 | 129 | 1,547 / 4 |
| June 2025–May 2026 trailing twelve months | 3,142 | 1,283 | 1,710 | 149 | 1,857 / 2 |

There is no calendar-year 2025 record. The trailing period must not be treated as 2025 or split into months. The export also contains annual 2019–2021. It contains all six outcomes and all periods as published. The other five outcomes have a trailing period of August 2025–July 2026. May 14, 2026 and December 7, 2026 are analysis dates for the annual and trailing rows respectively, not established release-version dates. No row-level provisional or final field is present.

The county sheet of the attached publisher workbook defines `Drug_OD` as “deaths from unintentional or undetermined intent drug overdose”. The incumbent includes additional intents. The CDC profile states, “When there are 1-9 deaths in an area, CDC uses a Bayesian model to calculate rates.” It describes a model that takes neighboring areas into account. The workbook defines `Rate` as “Rate of deaths per 100,000 people”, `Rate_M` as “Flag if rate is modeled”, and `Rate_M_CI` as “Credible interval for rate if rate is modeled”. These are not the incumbent age-adjusted rate, standard deviation, or reported 95% bounds. The saved documents do not establish the supplement's adjustment, population denominator vintage, interval probability, or the rule for the `10-50` range. The exact title and definitions of all fields are transcribed directly from the workbook by the parser.

`Rate_M=0` is a CDC-published non-modeled rate. `Rate_M=1` marks the rate, not the count. There are both numeric and unstable modeled rows. The literal `-999` means “Unstable Rate”; it is not a negative rate or zero. The parser flags numeric modeled rates and their credible intervals as modeled. It flags `-999` as unstable. The original credible interval string is not split into new variables. The parser preserves `1-9` and `10-50` in `value_as_published` as withheld exact counts and leaves their numeric slots empty. It does not use modeled rates to infer counts. Published exact counts and zeros remain exact, including two published zero counts with `Rate_M=1` outside `Drug_OD`. Blank interval or trailing-period fields are preserved and flagged as not applicable.

Every period and outcome contains the 50 states and the District of Columbia. County codes retain their text width and leading zeros. CDC says county of residence but does not state a boundary vintage. The diagnostic comparison uses the ending year's row 1 county list, not an assumed CDC boundary vintage. In each of 2022–2024, eight CDC codes do not occur in that same-year row 1 list: `09001`, `09003`, `09005`, `09007`, `09009`, `09011`, `09013`, and `09015`. No county code was crosswalked. Row 1 has no 2026 file for the trailing periods.

## Terms and retrieval provenance

The [saved CDC profile](../../snapshots/first-2025-12/row_11/miov-evidence/psx4-wq38.profile.json) names “Public Domain U.S. Government” (`USGOV_WORKS`) and links to <https://www.usa.gov/government-works>. The linked notice and current USAGov government-copyright page were already saved on December 3, 2026, at 00:58:20 UTC and 00:58:30 UTC respectively. The current policy states, “You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.” Project approval covers ordinary source citation and non-endorsement. No agreement was accepted. The existing CDC portal robots response from December 3 at 00:57:29 UTC allows the cited `/api/` paths and states “Crawl-delay: 1”. Reuse applies to this CDC portal resource and the expressly linked government-works notice, not to unrelated products. Addresses and hashes are in the sidecars and the existing [row 11 access record](../../access_test/row_11/record.md#request-log).

The existing [CDC methodology landing page attempt](miov-methods-landing.receipt.json) returned HTTP 403 on December 10, 2026, at 01:20:21.501871 UTC. Its saved denial body does not establish terms or methods. The prior successful publisher dictionary request used the named CDC attachment with an HTTP 303 to its storage host and then HTTP 200. The receipt records the redirect host, not the signed link. The workbook is available and was checked. The unavailable website page is a documentation gap. It did not prevent this integration. No credential or manual transfer is needed.

The profile was fetched by the prior `verify_alternate.py` investigation, using `probe_successor.py`. The whole workbook and CSV were fetched by `collectors/fetch_miov.py` in prior private job `20261210T012602Z-f23e1ba6-b5f0ed0bc469`. The saved scripts are execution evidence, not instructions to rerun the requests or to write to a checkout. The three response bodies were copied byte for byte. The parser and manifest registration in this package made no new requests. An earlier parser failed on the `10-50` range; the earlier incomplete output remains in its original private workspace and is not part of the package.

CDC suggests the citation wording: “Centers for Disease Control and Prevention, National Center for Injury Prevention and Control, Mapping Injury, Overdose, and Violence Dashboard (version date: [Month][Date], [Year]) Available at: https://www.cdc.gov/injury-violence-data/data-vis/index.html”. A dashboard version date is unverified. For this export, use: Centers for Disease Control and Prevention, National Center for Injury Prevention and Control. Mapping Injury, Overdose, and Violence - County. <https://data.cdc.gov/d/psx4-wq38>. Accessed 2026-12-10 UTC. No CDC endorsement is implied.

## Reproduce and integrate

The parser uses Python 3.12.3 and the standard library. It takes the saved source directory, a fresh writable output directory, and the row 1 reference directory. Run from the package root. Set `repository` to a checkout containing the validated row 1 references; create `scratch` in private staging before running.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 collectors/derive_miov.py \
  --input-directory snapshots/first-2025-12/row_11 \
  --output-directory "$scratch" \
  --row-1-reference-directory "$repository/snapshots/first-2025-12/row_01"
```

Local validation reconstructed 131,934 source rows and all 1,583,208 published cells in original row and column order. It also checked native time bounds, county keys, flags, retained numeric lexemes, and the complete dictionary. It matched 71,567 count-range markers to 71,567 suppression flags and 6,797 occurrences of `-999` in each of `Rate` and `Rate_M_CI` to 13,594 unstable flags. No duplicate county/outcome/period keys were found. The transfer and manifest checks verified original bytes and sizes, exact source hashes, and all 12 added snapshot entries. The credential-pattern scan found no matches in the package or extracted workbook contents. There was no new download or cross-version comparison.

The coordinator should verify [manifest-input.json](manifest-input.json) against the current row 11 manifest, copy the staged snapshot additions to their stated repository-relative paths, and add its `files` entries without replacing the incumbent inventory. Run the affected-source indexer for `first-2025-12 row_11`. The manifest-input generator targets the pre-integration manifest and is not needed to reconstruct the table after integration. No source manifest, global snapshot manifest, repository file, or shared staging area was changed in the worker run.

After integration, treat absence of a verified comparable post-2021 NCHS series and absence of a 2025 annual supplement as documented limitations of the current collection. Track any future publisher release separately. The rows in the supplement are not a scientific choice to use it in the dataset class.
