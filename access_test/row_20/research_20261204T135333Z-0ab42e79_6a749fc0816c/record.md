# Row 20: SAMHSA Treatment Episode Data Set, admissions

**Deferred.** The Drive folder listing identifies two episode ZIPs and one episode codebook by exact filename. It does not verify their contents. No matching private copies were present. The newly identified 2024 aggregate landing page and both codebook URLs returned HTTP 403 from SAMHSA. No numerical fetch ran. The handoff does not recover published annual state or metropolitan admissions aggregates by primary substance for the first collection.

## Access findings

This is an update to the [indexed record](../research_20261203T022819Z-35c5d659_0d8801ba93bb/record.md) and [first recovery pass](../research_20261203T210841Z-8a6345a0_2f4ec2a2f2da/supplement.md). The new input is the owner guide in [SubstanceNet_Deferred_Source_Recovery.zip](../../../SubstanceNet_Deferred_Source_Recovery.zip), matched against the [saved Drive listing](../../../collection_records/drive/visible-files.json). The guide identifies publisher URLs. It does not certify open redistribution terms, upload times, file sizes, or possession of all named products.

| Field | Finding |
|---|---|
| Row | 20 in [candidate_sources.md](../../../protocols/candidate_sources.md). |
| Source | SAMHSA Treatment Episode Data Set, admissions. |
| Official pages | The guide identifies the [2006–2023 episode release][old-release], [2024 episode release][new-release], both codebooks and the [2024 aggregate series page][aggregate]. Earlier official pages and HHS metadata remain in the indexed record. |
| Routes | Episode public-use Delimited CSV ZIPs and codebooks at the [guide's publisher addresses](handoff-inventory.json), with three matching Drive viewer leads. Published annual reports and detailed tables are a separate aggregate route. The [2024 aggregate page][aggregate] did not expose an attachment in this pass. The older HHS route returned metadata, not observations. |
| Barrier | SAMHSA returned three HTTP 403 denials on new documentation addresses. No consent screen, sign-in, payment or credential prompt appeared. The existing owner authorization allows processing the Drive handoff but does not override its destination host's robots rules. A private transfer of unchanged originals is a concrete alternative. |
| Terms files | The earlier [SAMHSA robots receipt and policy denials](../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) remain applicable to that host. The [Drive attachment robots receipt](../../row_19/research_20261204T135333Z-0ab42e79_a76374f8f7ee/drive-usercontent-robots.json) gives the address, UTC and SHA-256 for the [saved robots body](../../row_19/research_20261204T135333Z-0ab42e79_a76374f8f7ee/drive-usercontent-robots.txt). [New documentation receipts](requests.jsonl) give the addresses, UTC times and SHA-256 values of the three denial bodies. No readable license or publisher terms were obtained. |
| Terms result | Unclassified, not Out. The guide mentions a condition on distributing a publication for a fee but does not quote its wording. Neither codebook was readable, so the precise text and which publications or files it applies to are unverified. The earlier HHS public-access metadata is not redistribution permission. No terms were accepted. |
| Automated access | SAMHSA's saved robots reply was HTTP 403. Q-002 treats that response as setting no robots rule, not permission to bypass another HTTP denial. On December 4 at `16:54:47.102011+00:00`, `https://drive.usercontent.google.com/robots.txt` returned HTTP 200 with `User-agent: *` and `Disallow: /`. Neither GET nor HEAD was sent to that host in this pass. |
| Attribution wording | Not verified. Ordinary citation and non-endorsement do not require new approval. Capture verbatim product notices with the files. |
| Test fetch | None. Terms are unverified. No numerical file, numerical preview, or attachment headers were requested. See documentation results below. |
| Native geography | Annual aggregate metadata identifies state or reporting jurisdiction. Published metro coverage and identifiers remain unverified. The owner guide says the combined episode codebook describes state and metropolitan/micropolitan identifiers with recoding for small or unavailable CBSA values. That is a documentation lead, not verification of metro tables, identifier vintages, or county assignments. |
| Area covered | Earlier HHS metadata describes the United States, District of Columbia and Puerto Rico for the 2021 detailed tables. Current jurisdiction-level reporting coverage and other territories were not verified. |
| Native time step | Annual calendar year in the earlier HHS catalog. A public-use record represents an admission episode, not necessarily a distinct person. |
| First and last period | Earlier HHS study metadata identifies 1992 as the first admissions year and confirms aggregate editions through 2022. The guide adds 2024 aggregate and episode leads. No 2025 edition or latest published period was verified in this pass. |
| Collection period held | Earlier HHS metadata documents annual aggregate editions for 2017–2022, not verified numerical coverage. The guide labels the episode ZIPs 2006–2023 and 2024, but they are not published aggregates. The 2024 aggregate attachments, actual periods and state/metro detail are unverified. A modern combined file containing pre-2017 observations does not establish the release published immediately before January 2017. |
| Release schedule | Annual editions are documented in the earlier HHS catalog. New edition dates and publication lag are not verified. |
| Revisions | Not stated in readable material. No version comparisons ran. |
| History kept | Previous HHS metadata preserves earlier edition listings. The guide names a historical combined episode ZIP. Official retention of each required aggregate file remains unverified. |
| Suppression | Published aggregate thresholds and markers are not stated in readable material. The guide's mention of CBSA recoding refers to episode geography, not proof of aggregate suppression. |
| Definition breaks | Not verified for the collection period. Preserve primary-substance categories, reporting limitations and missing/suppressed markers by edition once verified. |
| Size | The guide lists the 2024 annual report at 6.19 MB and detailed tables at 11.77 MB. Neither size was verified at the file URL. The detailed tables would be header-only at the listed size. Episode ZIP sizes and total collection size are unknown. |
| Rate limits | No SAMHSA limit was readable. The three documentation requests used the project User-Agent, a 15-second request timeout and at least two seconds between requests. No redirect was followed. |
| Needs from Luke | No new permission question. An optional private transfer under the existing Drive instruction can supply the documentation and applicable original aggregates. No environment credential is requested. |
| Result | **Deferred.** Terms and a permitted, tested aggregate route are missing. Keep row 20 outside the fixed list. Published annual state and any metropolitan admission counts by primary substance remain absent. Do not synthesize replacement aggregates from episodes. |

## New documentation requests

| Address | Request start (UTC) | Result |
|---|---|---|
| [2024 annual report and detailed tables][aggregate] | `2026-12-04T17:09:10.171774+00:00` | HTTP 403, [118-byte HTML denial](aggregate-2024.html). |
| [2024 episode codebook][new-book] | `2026-12-04T17:09:13.295444+00:00` | HTTP 403, [118-byte HTML denial](codebook-2024.html), not a PDF. |
| [2006–2023 episode codebook][old-book] | `2026-12-04T17:09:15.350948+00:00` | HTTP 403, [118-byte HTML denial](codebook-2006-2023.html), not a PDF. |

All three bodies have SHA-256 `58bf2215b395dcac74c009aa98701854e43cbe54a1cd3a95fee6a647ca9910d4`. Do not retry the denials without changed access. The guide's newly identified episode pages and ZIPs were not requested after the documentation denials. No Drive viewer or attachment host was contacted.

## Private transfer, if supplied

Start with the available combined episode codebook to read its exact notice. For row 20 itself, prioritize the aggregate edition's own terms and public file listing, then the smallest applicable original aggregate or a header receipt for a file above 10 MB. The 2024 annual report is a potential test only if the terms pass and the exact file offers relevant state or metro data within the size limit. Seeing the aggregate landing page, or receiving episode CSVs, would not establish Ready.

For each available file, a person with permitted access may save the original via its public viewer or publisher page. Copy it unchanged to the indicated path on the droplet, outside Git. Restrict the private directories to the `substancenet` account (`0700`) and the copies to that account (`0600`). Do not use a Drive viewer's HTML as the original. No duplicate download is needed solely for provenance. Record the source page, public file URL if visible, any displayed notice verbatim, exact or approximate retrieval time and timezone if known, and any download error. Where no verified upload time is available, retain the owner's near-upload retrieval statement and leave the precise publisher retrieval time unknown. A manual copy or local check is not an agent download from Drive.

| Original file and public publisher address | Public Drive viewer | Private destination on droplet |
|---|---|---|
| [TEDS-A-2006_2023-DS0001-bndl-data-csv_v1.zip][old-zip] | [1zKL7Fdjt_aukF_ezD9h_I4HnkmJz_SU8](https://drive.google.com/file/d/1zKL7Fdjt_aukF_ezD9h_I4HnkmJz_SU8/view) | `~/.substancenet-drive/1zKL7Fdjt_aukF_ezD9h_I4HnkmJz_SU8/TEDS-A-2006_2023-DS0001-bndl-data-csv_v1.zip` |
| [teds-a-2006_2023-ds0001-info-codebook_v1.pdf][old-book] | [1yAk0gAw-PeRO6U6qq8fnFTgIPYJlifwM](https://drive.google.com/file/d/1yAk0gAw-PeRO6U6qq8fnFTgIPYJlifwM/view) | `~/.substancenet-drive/1yAk0gAw-PeRO6U6qq8fnFTgIPYJlifwM/teds-a-2006_2023-ds0001-info-codebook_v1.pdf` |
| [TEDS-A-2024-DS0001-bndl-data-csv_v1_0.zip][new-zip] | [16RUY1GvVYwG-7XY3dCB9roDLO_iReIXJ](https://drive.google.com/file/d/16RUY1GvVYwG-7XY3dCB9roDLO_iReIXJ/view) | `~/.substancenet-drive/16RUY1GvVYwG-7XY3dCB9roDLO_iReIXJ/TEDS-A-2024-DS0001-bndl-data-csv_v1_0.zip` |
| [TEDS-A-2024-DS0001-info-codebook_v1_0.pdf][new-book] | Not in the saved listing. | `~/.substancenet-drive/row_20-publisher/TEDS-A-2024-DS0001-info-codebook_v1_0.pdf` |
| [2024 annual report and detailed tables][aggregate] | No matching aggregate identified. Exact attachment names and direct URLs unknown. | `~/.substancenet-drive/row_20-publisher/` with original filename, if an in-limit test is permitted, or the public URL, headers and terms for an oversized attachment. |

Do not transfer the episode ZIPs for this access test. Their mapping is for provenance and potential later authorized work. Once a relevant aggregate and terms are supplied, verify format, bytes, SHA-256, period, geography, identifiers, suppression, units and the published primary-substance breakdown. Do not infer counts where tables are not available.

## Checks

`/usr/bin/python3 -B map_handoff.py` passed. The guide matched its packaged SHA-256. The saved listing had 50 unique filenames. The three exact Drive matches, publisher links, private destinations and absent local copies were checked. The three HTML denials matched their receipts for provenance, size and SHA-256. The copied reference to the Drive attachment robots response verified against its saved receipt and body. The largest saved response was 118 bytes. These checks do not validate the source's license, published numerical values, coverage or suppression. Collection-wide checks were not run.

[old-release]: https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/datafiles/teds-a-2006-2023
[new-release]: https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/datafiles/teds-a-2024
[aggregate]: https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/annual-report/2024
[old-zip]: https://www.samhsa.gov/data/system/files/media-puf-file/TEDS-A-2006_2023-DS0001-bndl-data-csv_v1.zip
[new-zip]: https://www.samhsa.gov/data/system/files/media-puf-file/TEDS-A-2024-DS0001-bndl-data-csv_v1_0.zip
[old-book]: https://www.samhsa.gov/data/system/files/media-puf-file/teds-a-2006_2023-ds0001-info-codebook_v1.pdf
[new-book]: https://www.samhsa.gov/data/system/files/media-puf-file/TEDS-A-2024-DS0001-info-codebook_v1_0.pdf

The local record check passed for all 24 fields and local links. The credential-pattern scan passed across all eight artifacts.
