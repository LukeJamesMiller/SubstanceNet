# Row 29 — CMS Provider of Services file

| Field | Finding |
|---|---|
| Row | 29 in [the candidate list](../../../protocols/candidate_sources.md). |
| Source | CMS Provider of Services file. See [CMS catalog][catalog]. |
| Official pages | [CMS QIES][qies], [CMS iQIES][iqies], [CMS CLIA][clia], and the [CMS version 1.1 catalog][catalog]. The [documentation and policy sections](#documentation-and-terms) identify the official methodology, dictionaries, and access policies. |
| Routes | Public date-specific record APIs and bulk CSVs are listed by quarter in [the extracted catalog inventory](catalog-inventory.json). CMS also lists a `latest` API alias for each family. The three product pages are public browser entry points. The catalog lists no separate manual-only file or applicant route for these titles. |
| Barrier | None for the [three tested APIs](#test-fetches) or listed direct CSV URLs. The [CMS API FAQ][faq] says, “No, you do not need to register for an API key.” An account, consent dialog, payment, signed agreement and manual download were not needed. |
| Terms files | The [provenance table](#documentation-and-terms) identifies the reused catalog, API policy, government-works notice, and robots evidence. |
| Terms result | Pass: public domain. Each of the three named CMS [catalog entries][catalog] says `public` and `Open` and links to the same U.S. government-works license. The [CMS API FAQ][faq] states, “Works of the U.S. Government are in the public domain, and you don’t need permission to reuse them, but an attribution to the agency as the source is appreciated.” |
| Automated access | The [CMS API FAQ][faq] documents scripted requests. [CMS robots][robots] says `User-agent: *` and `Crawl-delay: 10`. Its forbidden paths include `Disallow: /data-api/v1/download-request` and `Disallow: /data-api/v1/tracker/dataset/dataset_views/`. None of the test paths is disallowed. The tests used the project User-Agent and did not use either disallowed path. |
| Attribution wording | No mandatory citation wording is stated by the [CMS catalog][catalog] or [CMS API FAQ][faq]. Attribute CMS and name the exact release and family. The [linked usage notice][works] says, “You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.” The [CMS API FAQ][faq] states, “Your materials, however, shouldn’t give the false impression that the government’s endorsing your commercial products or services.” These routine conditions are owner-approved. |
| Test fetch | Three dated Q4 2025 APIs returned one provider record each. See [test fetches](#test-fetches) for exact requests, UTC times, bytes, and hashes. No bulk CSV was downloaded. |
| Native geography | Individual CMS provider/facility or clinical laboratory location. The [samples and dictionaries](#test-fetches) give CMS Certification Number or provider number, street address, city, state, ZIP, separate Social Security Administration state and county codes, and separate two-character FIPS state and three-character FIPS county codes. iQIES sample keys use lowercase. The FIPS county definitions' vintage is not stated. |
| Area covered | The [dictionaries](#documentation-and-terms) include codes for 50 states, the District of Columbia, Puerto Rico, the U.S. Virgin Islands, Guam, American Samoa and the Northern Mariana Islands. The CLIA [methodology](clia-methodology-derived.txt) describes U.S. clinical laboratories. Actual coverage across all listed jurisdictions, all quarters and each provider type was not enumerated. |
| Native time step | Quarterly facility and laboratory extracts, not a county-period aggregate. The [catalog][catalog] gives `R/P3M` for each title and separate quarter intervals per distribution. |
| First and last period | [Catalogued intervals][catalog]: QIES and CLIA, Q4 2011 through Q3 2026; iQIES, Q4 2023 through Q3 2026. The latest three aliases show catalog modification date 2026-10-16. These are earliest and latest served metadata labels, not verified dates of program inception. |
| Collection period held | [Inventory](#quarterly-inventory): 30 QIES, nine iQIES, and 30 CLIA CSV releases. QIES and CLIA lack Q1–Q3 of both 2017 and 2018 in this catalog. For QIES and CLIA the latest preceding *observation quarter* is Q4 2016; no original release date before January 2017 was verified. iQIES has no catalogued period before Q4 2023. |
| Release schedule | Quarterly. No fixed publication lag is stated in the [catalog][catalog] or checked methodology. For Q4 2025, CMS reports `modified` dates of 2026-01-12 (QIES), 2026-08-14 (iQIES), and 2026-07-06 (CLIA). These are catalog dates, not verified original release dates. The candidate's quarterly note is supported. |
| Revisions | [Catalog][catalog] modification dates are later than some dated filenames or file directories and cannot identify whether observations were revised. No general revision policy or provisional/final flags were stated in the checked catalog or [methodology files](#documentation-and-terms). |
| History kept | The [CMS catalog][catalog] keeps dated API and CSV routes and a moving latest alias. It does not demonstrate older Q1–Q3 releases before 2019 in QIES or CLIA, or every previously published vintage. Historical iQIES provider eligibility is also narrower than its quarter inventory implies; see [definition breaks](#definition-breaks). |
| Suppression | No explicit disclosure suppression rule or marker is stated in the checked [methodology and dictionaries](#documentation-and-terms). The [iQIES methodology](iqies-methodology-derived.txt) describes different missing-data cases: “Not Applicable” for a data element not pertinent to the provider type and “Not Available” for a pertinent element with no data available. Empty strings also occur in the [API samples](#test-fetches). These are not established suppression markers. |
| Definition breaks | Do not concatenate the families as interchangeable facilities. CMS [iQIES resources and Q4 2025 methodology](#definition-breaks) document a change of provider categories. The exact transition and overlap for every provider category are not verified. |
| Size | 29 of 69 sized: 3,203,754,769 advertised bytes; estimated full CSV payload 8.92 GB. See the [storage evidence](../research_20261203T193537Z-9fe6a610_33c6f4b00351/supplement.md). |
| Rate limits | [CMS robots][robots]: `Crawl-delay: 10`. The [API FAQ][faq] says 1,000 rows by default and up to 5,000 per request, recommends fewer requests on HTTP 429, and advises incremental randomized back-off on 5xx. A requests-per-time API quota is not stated. |
| Needs from Luke | None for the tested routes. The fixed-source-list decision still precedes collection. If selected, verify full inventory sizes and decide how to handle any repository-wide size barrier before collection. See [CMS API FAQ][faq]. |
| Result | **Ready.** Each catalog title has a public-domain license and a working dated API. Readiness does not establish every historical quarter, original release date, exact geography vintage, or full bulk size. See [API tests](#test-fetches). |

## Quarterly inventory

[The original CMS catalog][catalog] lists dated CSV/API pairs. [The extracted inventory](catalog-inventory.json) names each release with its exact interval, `modified` date, download URL, API URL and size-metadata URL. The `latest` alias is not another release.

| CMS title | Observation periods in the project window | Pre-window evidence |
|---|---|---|
| Provider of Services File - Quality Improvement and Evaluation System | 2017 Q4; 2018 Q4; Q1, Q2, Q3 and Q4 each year from 2019 through 2025. | [2016 Q4 resources](evidence/qies-prior-resources.json): 102,389,369 bytes. The catalog date is 2021-05-20. No original pre-January 2017 publication date was verified. |
| Provider of Services File - Internet Quality Improvement and Evaluation System | 2023 Q4; Q1, Q2, Q3 and Q4 in 2024 and 2025. | None catalogued. |
| Provider of Services File - Clinical Laboratories | 2017 Q4; 2018 Q4; Q1, Q2, Q3 and Q4 each year from 2019 through 2025. | [2016 Q4 resources](evidence/clia-prior-resources.json): 151,594,704 bytes. The catalog date is 2026-07-06. No original pre-January 2017 publication date was verified. |

Observed lags from quarter end to `modified` in the in-scope catalog: 10–1,107 days in QIES, 15–289 days in iQIES, and 187–3,109 days in CLIA. Many CLIA file entries share a 2026 modification date. These values do not measure the initial release schedule. Check a verified CMS historical release index for missing early quarters and the latest originally published pre-2017 file if the source is selected.

## Definition breaks

- [First iQIES resources](evidence/iqies-first-resources.json) name home health agencies, ambulatory surgical centers, and hospice for Q4 2023. The linked methodology is labeled Q4 2023–Q2 2025. The [Q4 2025 iQIES methodology](iqies-methodology-derived.txt) names these three categories plus nursing homes and organ procurement organizations. It states, “This ﬁle only contains information for providers who are active or who have a termination expiration date that is later than 01/01/2000.” It directs users to QIES for older terminated providers. The [current catalog][catalog] names additional categories. Do not retroactively apply the current list to earlier files.
- [Q4 2025 QIES methodology](qies-methodology-derived.txt) describes hospital and non-hospital provider locations and certification attributes. The [CLIA methodology](clia-methodology-derived.txt) describes regulated clinical laboratory testing as a separate program. A lab may be located in a hospital; the CLIA test is a lab record, not another hospital test.
- The [Q1 2025 QIES resources](evidence/qies-q1-resources.json) describe hospital and non-hospital facilities, but their CSV filename is `PQWB.POSQ.CLIA.DATA.MAR25.csv` and they link a CLIA methodology. The [dated Q1 QIES API](evidence/qies-q1-check.json) returned the same 473-field hospital record as the Q4 QIES API, with an identical response hash. That supports the API's hospital-family identity for one record. It does not certify the Q1 CSV or show that either whole quarter equals the other. If selected, validate the Q1 CSV against the dated QIES API and dictionary before use.

## Test fetches

| Family | Dated request | UTC | Status, format and bytes | Saved original and provenance |
|---|---|---|---|---|
| QIES | [Q4 2025, size=1](https://data.cms.gov/data-api/v1/dataset/0769ae17-aee8-4a3d-975e-094c3c26785f/data?size=1) | 2026-12-03 03:02:54.575796 | 200, JSON, 11,756 | [Body](evidence/qies-sample.body), [metadata and SHA-256](evidence/qies-sample.json) |
| iQIES | [Q4 2025, size=1](https://data.cms.gov/data-api/v1/dataset/b3f5bd56-a1a7-4e23-a3ae-214873a3fb1b/data?size=1) | 2026-12-03 03:03:05.238660 | 200, JSON, 3,936 | [Body](evidence/iqies-sample.body), [metadata and SHA-256](evidence/iqies-sample.json) |
| CLIA | [Q4 2025, size=1](https://data.cms.gov/data-api/v1/dataset/d3d2a421-d5ed-4d41-875f-579af4c3731f/data?size=1) | 2026-12-03 03:03:15.513588 | 200, JSON, 2,786 | [Body](evidence/clia-sample.body), [metadata and SHA-256](evidence/clia-sample.json) |

The three APIs supplied single records with respectively 473, 130 and 103 fields. The QIES record is provider `010001` in Dothan, Alabama. The iQIES record is provider `687123` in West Palm Beach, Florida. The CLIA record is laboratory `01D0026356` in Alabaster, Alabama. Location codes in these originals are text and retain leading zeroes. These are record tests only, not sample selections for the future dataset.

The [QIES Q4 2025 bulk CSV header](evidence/qies-headers.json) returned HTTP 200 and `Content-Type: text/csv` without `Content-Length`. No CSV body was requested. CMS reports the size through the dated resources API. The other two bulk CSV URLs were not fetched because a smaller official API request worked for each family.

## Size

| Family | CMS-reported sizes in bytes, with evidence | Q4 2025 size × catalogued in-period quarter count |
|---|---|---:|
| QIES | [2016 Q4](evidence/qies-prior-resources.json) 102,389,369; [2025 Q1](evidence/qies-q1-resources.json) 84,236,809; [2025 Q4](evidence/qies-resources.json) 51,436,939; [2026 Q3](evidence/qies-latest-resources.json) 10,757,357 | 1,543,108,170 bytes |
| iQIES | [2023 Q4](evidence/iqies-first-resources.json) 13,212,378; [2025 Q4](evidence/iqies-resources.json) 84,037,163; [2026 Q3](evidence/iqies-latest-resources.json) 238,101,556 | 756,334,467 bytes |
| CLIA | [2016 Q4](evidence/clia-prior-resources.json) 151,594,704; [2025 Q4](evidence/clia-resources.json) 217,293,360; [2026 Q3](evidence/clia-latest-resources.json) 221,994,249 | 6,518,800,800 bytes |

The estimates use a single-size proxy per family, not measured totals. The verified size variation makes the proxy especially uncertain for QIES and iQIES. The largest checked current file is iQIES Q3 2026, outside the collection period. The two 2016 Q4 files, if applicable, add 253,984,073 advertised bytes. No storage method or family inclusion has been decided. Some files require lossless splitting if the repository size plan permits collection. The aggregate may need a separate hosting decision. Use the [inventory's](catalog-inventory.json) dated resources endpoints to measure the exact selected scope and largest file before such a decision.

## Documentation and terms

The following existing evidence applies because each exact Provider of Services family is present in the same public CMS catalog and points to the same government-works notice. The CMS API FAQ and CMS data portal robots apply to the tested API and CSV host. No CMS.gov website request was necessary.

| Evidence and original address | Saved body and full provenance | UTC (2026-12-03) |
|---|---|---|
| [CMS catalog][catalog] | [Body](../../row_16/evidence/legacy-catalog.txt), [address, status and SHA-256](../../row_16/requests/legacy-catalog.json) | 01:33:10 |
| [CMS API FAQ][faq] | [Body](../../row_16/evidence/api-faq.txt), [address, status and SHA-256](../../row_16/requests/api-faq.json) | 01:32:26 |
| [USA.gov license link](https://www.usa.gov/government-works) | [Body](../../row_16/evidence/works-policy.txt), [address, status and SHA-256](../../row_16/requests/works-policy.json) | 01:33:47 |
| [Current USA.gov notice][works] | [Body](../../row_16/evidence/works-current.txt), [address, status and SHA-256](../../row_16/requests/works-current.json) | 01:33:57 |
| [USA.gov robots](https://www.usa.gov/robots.txt) | [Body](../../row_16/evidence/works-robots.txt), [address, status and SHA-256](../../row_16/requests/works-robots.json) | 01:33:37 |
| [CMS robots redirect](https://data.cms.gov/robots.txt) | [Empty original](../../row_16/evidence/data-robots.txt), [HTTP 302, address and SHA-256](../../row_16/requests/data-robots.json) | 01:30:47 |
| [CMS robots final][robots] | [Body](../../row_16/evidence/data-robots-final.txt), [address, status and SHA-256](../../row_16/requests/data-robots-final.json) | 01:31:00 |

The catalog methodology URLs for [QIES](evidence/qies-method.json), [iQIES](evidence/iqies-method.json), and [CLIA](evidence/clia-method.json) returned HTTP 200 application shells with no readable methodology text. The official resources APIs provided direct document links instead. The direct method PDFs are saved with exact addresses, times and hashes for [QIES](evidence/qies-pdf.json), [iQIES](evidence/iqies-pdf.json), and [CLIA](evidence/clia-pdf.json). Their layout-preserving text files are labeled as derived. The dated dictionaries are saved with exact addresses, times and hashes for [QIES PDF](evidence/qies-target-dictionary.json), [iQIES workbook](evidence/iqies-target-dictionary.json), and [CLIA PDF](evidence/clia-target-dictionary.json). The latest iQIES resources link a different dictionary; the Q4 2025 workbook was used for the Q4 2025 evidence.

## Checks and remaining work
- An initial field-count check used an incorrect expected count and failed. A corrected check found all 24 required fields nonempty. Relative file links exist. An artifact-wide credential pattern scan found no matches. The three application shells were confirmed to contain JavaScript markup rather than readable methodology.

- [The test program](probe.py) made 24 official CMS requests after validating the applicable catalog and policy. [The offline validator](validate.py) passed checks on 24 provenance records, 23 original bodies, a header-only response, URL host, SHA-256, the 10 MB maximum, and intervals of at least ten seconds. The largest saved response is the 6,141,361-byte QIES dictionary. No new response matched the credential patterns. No redaction was needed.
- The validator passed seven reused evidence hash and size checks, the exact title license checks, the quarterly pairing and inventory counts, the sample record shapes and location fields, three dictionary format checks, ten CMS-reported CSV size checks, and the QIES Q1 sample comparison. The PDF text extraction used the [existing Poppler helper](../../row_18/research_20261203T022819Z-35c5d659_70da8b8920f1/read_pdf.cc) with Poppler 24.02.0. The iQIES workbook ZIP integrity check passed.
- The three HTML documentation shells and the missing CSV header length are technical limitations, not permission barriers. The CMS PDFs and resources metadata supplied alternate evidence. Full jurisdiction and county-vintage verification, missing early quarters, original baseline publication dates, QIES Q1 2025 CSV identity and exact full sizes remain unverified. Check them against CMS's dated resources and releases if selected. No question is required to use the tested routes.

[catalog]: https://data.cms.gov/v1-1-data.json
[faq]: https://data.cms.gov/sites/default/files/2026-09/e5bb2f9f-313c-4943-8705-69bc21b8ec42/api-faq-1-7.txt
[works]: https://www.usa.gov/government-copyright
[robots]: https://data.cms.gov/sites/default/files/2026-12/9f019a63-c465-44f1-9d27-20d673c9e140/robots.txt
[qies]: https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-quality-improvement-and-evaluation-system
[iqies]: https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-internet-quality-improvement-and-evaluation-system
[clia]: https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-clinical-laboratories

## Storage follow-up

CMS advertises 3,203,754,769 bytes for 29 of 69 identified family-quarters. The 8.92 GB total is an estimate; 40 files are unsized. The Q1 2025 QIES filename still conflicts with its family label. Verify its contents, original release dates and remaining sizes if selected. The three public-domain API tests stand. See the [storage evidence](../research_20261203T193537Z-9fe6a610_33c6f4b00351/supplement.md).

Storage or scope for collection awaits [Q-032](../../../QUESTIONS.md#q-032-open). This does not change the passing access test.

[Q-032](../../../QUESTIONS.md#q-032-ruled): If selected, publish the unchanged CMS Provider of Services originals as public GitHub Release assets. Keep the manifest, addresses, sizes and hashes in Git. Split oversized assets losslessly if necessary.
