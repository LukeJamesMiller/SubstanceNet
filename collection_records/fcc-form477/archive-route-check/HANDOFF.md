# Row 50: historical FCC Form 477 whole-original routes

**Partial. No complete original, derived data, or release asset was produced.** Q-033 authorizes unchanged historical FCC Form 477 deployment originals as public GitHub Release assets. It does not authorize later Broadband Data Collection products. No Broadband Data Collection, mirror, or alternate proxy route was used.

## Official inventory

The saved [FCC Open Data catalog](https://opendata.fcc.gov/data.json) has 60 entries. `saved-inventory-audit.json` matches all 14 Form 477 fixed deployment entries to the saved release inventory and records both input hashes. Each entry lists a bulk CSV export and JSON and XML query endpoints. None lists a static ZIP or a state archive. The saved release profiles link the historical FCC download index, not individual state archive URLs. The two previously attempted FCC indexes returned HTTP 403; neither was requested again. This review does not establish that the FCC never published state archives. A `stateabbr` filter or a set of paginated queries would create extracts rather than preserve whole, publisher-defined original files.

Ten catalog editions cover nine distinct reference dates from June 2017 through June 2021. Treat the two June 2020 editions as alternate versions, not extra periods. The FCC's [2024 Section 706 report](https://docs.fcc.gov/public/attachments/FCC-24-27A1.txt) documents December 2021 Form 477 data, but the saved evidence does not show a verified downloadable deployment original for that date. No qualifying release published before January 2017 was verified. An observation dated in 2016 is not evidence of a pre-January 2017 publication.

## Bounded route tests

Both new requests used `SubstanceNet-collector (research dataset; University of Missouri-Kansas City)` and did not follow redirects. Existing host-specific robots evidence was reviewed first. The Transition FCC robots request returned HTTP 403 in the earlier investigation, so Q-002 supplies no robots rule for that reply. The FCC Open Data robots file permits the export path and states `Crawl-delay: 1`. Prior FCC website-policy retrieval returned 403; its text remains unverified. The catalog for June 2018 points to the government-works reuse notice. Use FCC Wireless Competition Bureau attribution and do not imply endorsement. No credentials or agreements were used.

| Probe | Result | Consequence |
|---|---|---|
| December 2017, plausible direct FCC Transition national ZIP candidate based on the archive naming pattern. Not a verified catalog link. HEAD only. | HTTP 403. The response advertised 495 bytes of `text/html`, not an archive. | Do not retry unchanged or infer that the guessed path exists. No archive headers, size, or validator established. |
| June 2018 V1, official FCC Open Data CSV export. `GET` with `Range: bytes=0-511` and `Accept-Encoding: identity`. | HTTP 200, not 206. No `Content-Range`, `Accept-Ranges`, or `Content-Length` was returned. The ETag was weak. Stopped without reading the export body. | No range-resume contract on the tested export. A conditional second range is not justified. Do not use this response or the June 2017 prefix to assemble a file. |

The exact addresses, times, headers, and outcomes are in `route-evidence/transition-dec2017.json` and `route-evidence/socrata-jun2018.json`. Neither test collected observations. No June 2017 request was repeated, and no alternate June 2017 presentation was downloaded. The previous June 2017 transfer receipt separately records that it used a non-project User-Agent. Its timing remains useful as a rough planning estimate, not evidence of performance using the required header.

## Next technical action

No verified whole-original route executable within the 30-minute job was established. The known national export remains a candidate for a longer private, deterministic transfer, not for splicing. The earlier prefix delivered 115,343,360 gzip bytes in 220 seconds, about 0.52 MB/s. The prior 1.75 GB estimate implies roughly 56 minutes for transfer alone at that rate. Size, throughput, and completion are unverified. If the coordinator can allocate a longer slot, use the current exact-User-Agent collector, allow time for local verification and lossless derivation, and capture a new complete stream. Otherwise use a genuinely new FCC-published archive URL when verified. A static resume route would require applicable terms, a successful `206`, exact `Content-Range` and total size, and a second disjoint conditional `206` with the same strong ETag before assembling any original. A partial archive or a denial is not a dataset. No owner action is established by these tests.

`audit_saved_inventory.py` and `probe_archive_routes.py` passed Python compilation. The saved inventory check passed for all 14 matching entries and their three distributions each. Local receipt checks confirmed the exact User-Agent, the two actual statuses, absence of `Content-Range` and saved response bodies, and that neither request targeted June 2017. No file-integrity or derivation check for a complete original ran because no complete original was acquired.
