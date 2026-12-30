# Row 51: MIT Election Lab county presidential returns, Q-020 handoff

**Recommendation: Needs Luke under Q-020.** The handoff verifies that the deposit delivers real original files, but the vote file is version 20, not the requested version 17. Its uncompressed size exceeds the 10 MB test cap. Do not count this as the specified version 17 test, include version 20 in the collection-period proposal, or duplicate the root archive as an access-test response. Keep Q-020 pending for the correct file rather than opening a separate permission question.

This supplement updates the [row 51 access record](../research_20261203T022819Z-35c5d659_7c8699b13d42/record.md). The deposit is [County Presidential Election Returns 2000-2024](https://doi.org/10.7910/DVN/VOQCHQ). The evidence identifies an owner-side guest download, not an unattended route from the droplet. The earlier HTTP 400 guestbook failures still apply to the tested automated routes. No network request, agreement acceptance, account use, or collection occurred in this follow-up.

## Handoff and provenance

Luke supplied [`dataverse_files.zip`](../../../manual/row_51/dataverse_files.zip) through [Q-020](../../../QUESTIONS.md#q-020-open). The [pinned repository handoff](https://github.com/LukeJamesMiller/SubstanceNet/blob/4323a27d396beae5a89a6771763e9df539aef457/dataverse_files.zip) matches local Git blob `7b41e752ef348e2259d10dc020ffb41c98bc73c9`. The handoff commit is dated 2026-12-03 19:19:59 UTC. It is not the browser retrieval time. The exact original browser request, HTTP status, and retrieval time were not supplied. The ZIP entries record 2026-12-03 14:18:30 through 14:18:32 without a timezone. These are not verified retrieval timestamps.

The root ZIP contains 837,285 bytes. Its SHA-256 is `5c9fc55d0c4a712d0a1e321408312a86acd332773a4c529201c66c72fe168ad3`. The three uncompressed members total 10,229,392 bytes. The root archive was already in Git. The validator read its bytes in place without saving any extracted member. The small compressed size does not make the returns member eligible for the authorized test.

The [saved version inventory reply](../research_20261203T022819Z-35c5d659_7c8699b13d42/evidence/dv-versions.json) records a GET of `https://dataverse.harvard.edu/api/datasets/3239428/versions` at 2026-12-03 04:02:33.310907 UTC. The metadata returned HTTP 200. The original names, formats, sizes, and MD5 values came from that verified response. The file links below are unsigned identifiers, not asserted browser request URLs.

| ZIP member | Uncompressed bytes | Measured MD5, equal to the published checksum | Dataverse identity |
|---|---:|---|---|
| `countypres_2000-2024.csv` | 10,222,208 | `bd6661282936006b4ef4f5ee71418f3e` | [V20 depositor CSV, file 13573089](https://dataverse.harvard.edu/api/access/datafile/13573089?format=original). Released 2026-02-25 19:00:32 UTC. All return rows carry `version=20260225`. The ingested V20 `.tab` is a separate 9,845,506-byte representation. |
| `County Presidential Returns 2000-2024.md` | 2,604 | `bb49e28faf9b18266665ab01dccf295f` | [Codebook, file 11723285](https://dataverse.harvard.edu/api/access/datafile/11723285), shared by V14–V20. |
| `sources-president.csv` | 4,580 | `ee979c4c5ea7a6df903db86dab3f869e` | [Depositor source-list CSV, file 10493708](https://dataverse.harvard.edu/api/access/datafile/10493708?format=original), shared by V13–V20. The ingested `.tab` is listed at 5,038 bytes. |

[Version 17, file 13256842](https://dataverse.harvard.edu/api/access/datafile/13256842?format=original), was released 2025-12-18 15:20:16 UTC. Contrary to the original CSV description in Q-020 and the prior release table heading, V17 metadata describe its depositor original as `countypres_2000-2024.tab`, media type `text/tsv`, at 8,614,032 bytes. The dated version inventory declares MD5 `1683a40cc6da8b7342148f4bbdf1d461`. The ingested tabular representation is 9,935,654 bytes. Both representations have the `.tab` extension. Neither is present in the ZIP. Identify the V17 original by version, ID, format, byte count and checksum, not extension alone.

## Terms and next manual step

The [owner-supplied guest notice excerpt](guest-notice.txt) was transcribed from Q-020. Its SHA-256 is `429be3e7394b55f14c0c22328b5ac6da345e61f314b1acc2f06fd7a25e9c9675`. Q-020 identifies the [Harvard Dataverse deposit](https://doi.org/10.7910/DVN/VOQCHQ) as the source; the browser capture time and exact agreement screen URL are not stated. This is not a full guestbook screen capture. The notice confirms CC0 1.0 and asks to use the dataset-page citation. Keep the supplied terms and cite the correct version. Do not reproduce any guestbook answers or accept a separate API agreement.

Ask Luke to complete the existing handoff, not to repeat the permission decision. In the public deposit, select V17 and the **Original File** representation of file `13256842`. Supply that unchanged member and the unsigned public address and UTC browser retrieval time. Do not supply guestbook answers, cookies, or temporary download links. No environment variable, registration, or API agreement is requested. In-period releases besides V17 have not been verified by file download.

## Observed scope and raw markers in the supplied V20 file

These findings describe the existing archive only. They do not establish the contents of V17. The [codebook](https://dataverse.harvard.edu/api/access/datafile/11723285) states that the source is official state election records and that the counts generally omit some candidates. The 51-row state source list provides source, certification, notes and missing-vote columns. The codebook warns that 2004 Alaska district returns substantially overstate votes cast. It documents state/district combinations in `county_fips` for Alaska. The codebook does not establish a single nationwide Census boundary vintage or define a formal suppression rule.

The original CSV has 94,151 rows and 12 columns. It covers presidential elections of 2000, 2004, 2008, 2012, 2016, 2020, and 2024. All seven elections contain records for all 50 states and the District of Columbia. No territory occurs. This does not establish complete county coverage. For example, both in-scope elections use Alaska district labels and Connecticut's eight county labels rather than nine planning-region labels. There are 3,155 distinct state/name/code triples in 2020 and 3,154 in 2024. These are not verified counts of Census counties.

| Raw observation | 2020 | 2024 |
|---|---:|---:|
| Return rows | 22,093 | 21,534 |
| Four-digit `county_fips` strings | 2,781 | 2,833 |
| Seven-digit `county_fips` strings | 5 | 0 |
| Literal `NA` in `county_fips` | 4 | 0 |
| Literal `NA` in `candidatevotes` | 0 | 37 |
| Literal `0` in `candidatevotes` | 2,113 | 1,225 |
| Empty `party` | 0 | 501 |
| Empty `mode` | 0 | 2,795 |

`totalvotes` is a digit string throughout the file. Its 50 literal zero values occur before 2020. The 52 literal `NA` geography markers and 37 literal `NA` candidate-vote markers are not established as suppression. `mode` is `TOTAL` throughout 2000–2016. Both 2020 and 2024 contain `TOTAL` and other mode labels. Do not equate blank mode with `TOTAL`, add all modes together, pad codes, or assign district totals to counties in an access test. Preserve the raw strings and defer construction decisions.

## Checks executed

- [Offline validator](validate_handoff.py): the saved metadata receipt size and SHA-256 passed. ZIP member inventory, CRC integrity, member hashes, identities, CSV schema, row counts and election jurisdictions passed. The requested V17 identity and the cap on the supplied returns CSV did not pass. See [machine-readable output](validation.json) for all member hashes and profile counts.
- `git hash-object dataverse_files.zip` and `git rev-parse HEAD:dataverse_files.zip` agreed. This identifies the handoff bytes, not the publisher's HTTP response.
- The earlier evidence validator passed its checks of 24 request records, 22 body hashes, two recorded header replies, the 20-release inventory, and the 24 original access-record fields. Its earlier file-access outcomes were not rerun.
- The configured credential patterns and signed-query checks matched zero of the three ZIP member bodies. No archive comments or member comments were present. No private answer was copied to the supplement or emitted by the validator.
- The validator reproduced byte-identical JSON on rerun. Whole-file zero and geography-marker totals passed a separate check against that JSON. Supplement local links resolved. The configured pattern scan matched none of the four new artifacts.
