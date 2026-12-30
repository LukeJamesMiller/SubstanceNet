# Row 30: SAMHSA treatment facility listings

**Deferred.** HHS catalog entries identify annual SAMHSA site directories, but do not serve the listings. Two SAMHSA edition pages returned HTTP 403. The current FindTreatment.gov application documents a search export and a separately approved API. Neither provides verified historical listings. The applicable reuse terms and a public listing response remain unverified.

| Field | Finding |
|---|---|
| Row | [30](../../../protocols/candidate_sources.md). |
| Source | SAMHSA treatment facility listings. The [2024 substance use directory profile][directory-profile] describes federal, state, local, and private treatment sites and their reported services. The [2024 mental health directory profile][mh2024] describes a parallel facility directory. The [2022 annual survey report][survey] summarizes N-SUMHSS results. A survey report or a state aggregate is not an address-and-services directory. |
| Official pages | [HHS directory catalog][catalog], [broad facility search][facility-catalog], [2025 catalog search][catalog2025], [2024 directory profile][directory-profile] and [archive profile][archive]; SAMHSA's [2024 report page][samhsa2024], [2023 report page][samhsa2023] and [library search][library]; [FindTreatment.gov][locator], [locator shared application bundle][bundle], [API request form][api-form], [API developer guide][guide], and [2012 HHS locator profile][legacy-profile]. The [request log](requests.jsonl) lists all 24 addresses, UTC times, statuses, and applicable sizes and hashes. |
| Routes | **Annual bulk files:** SAMHSA reports link or advertise edition-specific files. The [2022][su2022], [2023][su2023], [2024][su2024], and parallel [2024 mental health][mh2024] catalog entries explicitly say PDF and Excel. Direct attachment URLs were not verified. The [2024 HHS profile][directory-profile] is a link record. Its [archive profile][archive] tracks updates, not an independently established source of listings. **Current web form:** the [FindTreatment.gov application][bundle] offers search by location and search-result downloads in CSV or Excel, with optional service fields; Excel includes the code reference and CSV does not. **Current approved API:** the [August 17, 2026 developer guide][guide] documents JSON at `https://findtreatment.gov/locator/exportsAsJson/v2`, with location and service filters. The [form][api-form] is the documented application route. **Former locator:** the [2012 HHS profile][legacy-profile] points to the old `findtreatment.samhsa.gov` host. Its [robots URL][legacy-robots] redirected to the current host's robots URL. No historical export route was verified through that metadata. |
| Barrier | Annual bulk files: none stated by the [2024 profile][directory-profile]; the [2024][samhsa2024] and [2023][samhsa2023] landing pages and the [library search][library] returned technical HTTP 403 responses. Current web form: no sign-in or payment is stated in the readable [application text][bundle]; reuse terms and actual export behavior were not verified. Current API: application; the [form copy in the application bundle][bundle] asks for organization name, external server IP addresses, request description, intended use, frequency, and technical contact information. API credentials, if any, are not specified in the material examined. No form was submitted. No manual-only route was established. |
| Terms files | The [provenance log](requests.jsonl) pairs each saved body with its exact URL, UTC time and SHA-256. See [locator robots](evidence/locator-robots.txt) at [robots URL][locator-robots]; the [generic terms lead shell](evidence/locator-terms.html) at [terms lead][terms], [current SAMHSA website policy denial](evidence/samhsa-current-policy.html) at [policy][policy], and the linked [privacy denial](evidence/samhsa-privacy.html) and [disclaimer denial](evidence/samhsa-exit-disclaimer.html) at [privacy][privacy] and [disclaimer][disclaimer]. The locator's access requirements are in the [saved application bundle](evidence/locator-common.js) and [developer guide](evidence/developer-guide.pdf). The [2024 HHS profile](evidence/directory-2024-profile.json) declares access rights, not a license. The [2012 profile](evidence/locator-profile.json) records a legacy license link, not a current license statement. Reused the earlier [SAMHSA robots/policy evidence](../../row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl) for `www.samhsa.gov` and the [HHS Data Portal robots evidence](../../row_12/evidence/hhs-robots.txt) at [HHS robots][hhs-robots] with [address, time and hash](../../row_12/requests/hhs-robots.json). The research-library robots failure was inadvertently repeated once and is preserved in the log. |
| Terms result | Not classified for the annual files or the current locator. The [2024 profile][directory-profile] says “Public - No restrictions on access” and is silent on reuse. The locator's [terms lead][terms] is the same shell as its homepage; the [SAMHSA policy][policy], [privacy][privacy], and [disclaimer][disclaimer] replies were denials, not silent terms pages. The [2012 profile][legacy-profile] links to the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1.0/) for a legacy link record; do not infer that its share-alike condition covers the current export or annual files. No legacy dataset was requested. |
| Automated access | [FindTreatment.gov robots][locator-robots] returned HTTP 200 with `User-agent: *` and an empty `Disallow:`. The [guide][guide] says, “The purpose of this document is to provide instructions to the approved user on how to use FindTreatment.gov API.” The [FAQ in the application bundle][bundle] directs third parties to the registration form. No general automation clause was verified for the web form or files. Under Q-002 the earlier [SAMHSA robots][samhsa-robots] HTTP 403 and the [library robots][library-robots] HTTP 403 establish no robots rules. The [store robots][store-robots] response redirected to the same library robots path (with explicit port 443). These robots outcomes do not override application-level blocks. The [HHS portal robots][hhs-robots] specifies `Crawl-delay: 1`; the tested catalog and metadata API paths are not disallowed. |
| Attribution wording | Not stated in the [2024 directory profile][directory-profile], [current guide][guide], or the readable application text. No edition-specific citation clause was verified in the denied [original pages][samhsa2024]. Ordinary source citation and non-endorsement are owner-approved. |
| Test fetch | None. The [2024 edition landing page][samhsa2024] GET at `2026-12-03T03:03:00.118792+00:00` and the [2023 edition landing page][samhsa2023] GET at `2026-12-03T03:03:01.270243+00:00` each returned HTTP 403 and 118 bytes of HTML. The denials are [saved for 2024](evidence/samhsa-directory-2024.html) and [2023](evidence/samhsa-directory-2023.html). The [locator][locator] GET returned HTTP 200 at `2026-12-03T03:02:48.591902+00:00`, with 4,987 bytes of application shell HTML ([saved](evidence/locator.html)). The [guide][guide] returned HTTP 200 at `2026-12-03T03:03:40.456573+00:00` as a 330,858-byte PDF ([saved](evidence/developer-guide.pdf)). It contains a documentation example, not a live site export. No directory attachment or live facility-data endpoint was requested because no relevant reuse basis was established and the API requires approval. |
| Native geography | Facility address, ordered by state, city and facility name in the [2024 directory profile][directory-profile]. The [developer guide][guide] sample schema includes address lines, city, state, ZIP, latitude, longitude, facility type and service descriptions/codes. A stable site identifier across releases and the county boundary vintage are not stated. No county attribution was made. |
| Area covered | The [current locator][locator] describes the United States and its territories; the [guide][guide] lists U.S. state IDs including the District of Columbia. The exact territories with live rows were not verified. The [2015 substance use catalog entry][su2015] says “This Directory includes All US States and Territories.” Individual jurisdiction coverage in the [2024 edition profile][directory-profile] is not stated. Listings are not necessarily a census of facilities: the substance use directory describes approvals and survey response criteria. |
| Native time step | One edition for a survey vintage in the [annual file series][directory-profile]. The [locator][bundle] is a live current listing with multiple update intervals, not a dated annual panel. |
| First and last period | In the [directory catalog search][catalog], the earliest identified substance use directory label is [1975][su1975]; first-ever edition not stated. The latest substantiated directory label for each product is 2024 ([substance use][su2024], [mental health][mh2024]), based on the 2023 survey. The [2025 search][catalog2025] did not establish a 2025 listing. This does not prove none was published. The current locator does not expose a verified observation date range in the [guide][guide]. |
| Collection period held | The catalog documents edition labels 2017 through 2024 for both directory products, with two substance use records labeled 2016 and one mental health record labeled 2016. See the edition table below. These are metadata leads, not verified file access or publication timestamps. Original release dates, the latest release actually dated before January 2017, and the availability of 2025 files remain unverified. The [2024 profile][directory-profile] has a 2025 harvest date, which is not the original publication date. |
| Release schedule | The directory metadata attest consecutive annual edition labels and typically cite survey responses from the preceding year ([2024 profile][directory-profile], [2023 profile][su2023], [2022 profile][su2022]). An October schedule and exact publication lag are not stated in these records. The [locator FAQ text][bundle] says all listing information is updated annually from N-SUMHSS, qualified new facilities are added monthly, and reported name, address, telephone and service changes are made weekly. |
| Revisions | The [locator FAQ][bundle] documents ongoing corrections in the current listing. The [2024 directory profile][directory-profile] notes that services can change. Past edition revision policy and final/provisional labels are not stated. The [HHS archive profile][archive] does not verify revisions to facility observations. |
| History kept | Older [HHS catalog metadata][catalog] remain visible. Historical directory file retention was not tested successfully. The [approved API guide][guide] shows current geographic and service queries; no as-of date or historical-edition parameter is documented. |
| Suppression | No cell suppression or special marker is stated in the [2024 directory profile][directory-profile] or [locator guide][guide]. The guide's illustrative JSON contains nulls; their meaning and live prevalence are not stated. Eligibility and survey-response conditions describe which sites are listed, not suppressed counts. |
| Definition breaks | The [substance use 2021 edition][su2021] describes the 2020 N-SSATS and the [2022 edition][su2022] cites the 2021 N-SUMHSS. The [mental health 2020 edition][mh2020] describes the 2019 N-MHSS and the [2022 edition][mh2022] cites the 2021 N-SUMHSS. The surveys changed; exact cross-edition changes in service codes, site coverage, and comparability remain unverified. |
| Size | Largest single directory file and collection-period total are not stated in the [directory profile][directory-profile]. Only documentation sizes are recorded. The current [locator export UI bundle][bundle] implements a 20,000-result range per download; observed file size and national completeness are unverified. |
| Rate limits | No request frequency limit is stated in the [developer guide][guide]. The [application][bundle] asks for anticipated frequency; a paginator or export range is not a request rate. The separate [HHS portal robots][hhs-robots] requires a one-second delay. |
| Needs from Luke | None established for the annual files. No credential or download by hand requested. Do not apply for the current API on Luke's behalf. Revisit whether an owner application is needed if an official API history or other distinct in-scope coverage is established. No environment variable assigned. See [locator developer guide][guide]. |
| Result | **Deferred.** [2023 and 2024 SAMHSA landing pages][samhsa2024] returned HTTP 403. The [library search][library] also returned HTTP 403. No annual file link or applicable license was verified. Next action: use an official direct attachment or edition index if newly identified, or wait for a change in access. Verify the edition's reuse notice and size before a small directory test. Then verify the 2016 candidates, 2025 availability, address and service fields, territorial coverage, and edition-specific service definitions. Do not use the current locator or survey aggregates as a historical replacement. |

## Directory edition leads

These are title years or years explicitly stated in the edition descriptions. They are not date-stamped facility observations. Documentation for 2021 substance use and mental health uses unnumbered titles. The 2021 and 2022 substance use metadata point to the same generic original SAMHSA report URL; they do not establish that both files are still there.

| Edition label | Substance use treatment directory | Mental health treatment directory |
|---|---|---|
| 2016 (preceding-release leads) | [Programs][su2016prog]; [Facilities][su2016fac] | [2016][mh2016] |
| 2017 | [2017][su2017] | [2017][mh2017] |
| 2018 | [2018][su2018] | [2018][mh2018] |
| 2019 | [2019][su2019] | [2019][mh2019] |
| 2020 | [2020][su2020] | [2020][mh2020] |
| 2021 | [2021][su2021] | [2021][mh2021] |
| 2022 | [2022][su2022] | [2022][mh2022] |
| 2023 | [2023][su2023] | [2023][mh2023] |
| 2024 | [2024][su2024] | [2024][mh2024] |
| 2025 | Not verified in the [catalog search][catalog2025]. | Not verified in the [catalog search][catalog2025]. |

## Local checks

`python3 -B validate.py` passed. All 24 required fields are populated, the local links resolve, and all 24 saved documentation responses match recorded byte sizes and SHA-256 hashes. The largest saved body is 1,813,412 bytes. No credential-pattern matches occurred in the artifacts or the 51 screened PDF Flate streams. The guide text was inspected with the local [stream reader](extract_guide.py) after `pdftotext` was not available. The directory catalog returned all 68 reported hits; the narrower 2025 search returned all 56 reported hits. The broad facility search returned 250 of 521 hits and was not enumerated further because it had poorer specificity than the complete directory query. The two site-directory landing-page denials and the absence of a live data test remain unresolved. Cross-source inventory and publication checks are for the coordinator.

[catalog]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=National%20Directory%20Treatment&limit=250
[facility-catalog]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=treatment%20facility&limit=250
[catalog2025]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%222025%20National%20Directory%22&limit=100
[directory-profile]: https://healthdata.gov/api/views/4p2u-z9ym.json
[archive]: https://healthdata.gov/api/views/a5cf-hdbr.json
[samhsa2024]: https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment
[samhsa2023]: https://www.samhsa.gov/data/report/2023-national-directory-of-drug-and-alcohol-use-treatment-facilities
[library]: https://library.samhsa.gov/?search=National%20Directory%20of%20Drug%20and%20Alcohol
[locator]: https://findtreatment.gov/
[bundle]: https://findtreatment.gov/assets/javascripts/locator_common_bundle.js
[guide]: https://findtreatment.gov/assets/FindTreatment-Developer-Guide.pdf
[api-form]: https://findtreatment.gov/api-request-form
[legacy-profile]: https://healthdata.gov/api/views/rc4r-htat.json
[legacy-robots]: https://findtreatment.samhsa.gov/robots.txt
[locator-robots]: https://findtreatment.gov/robots.txt
[samhsa-robots]: https://www.samhsa.gov/robots.txt
[hhs-robots]: https://healthdata.gov/robots.txt
[library-robots]: https://library.samhsa.gov/robots.txt
[store-robots]: https://store.samhsa.gov/robots.txt
[terms]: https://findtreatment.gov/terms-of-use
[policy]: https://www.samhsa.gov/about/laws-regulations-policies/website
[privacy]: https://www.samhsa.gov/about/laws-regulations-policies/website/privacy
[disclaimer]: https://www.samhsa.gov/about/laws-regulations-policies/website/exit-disclaimer
[survey]: https://healthdata.gov/d/gqfw-svd5
[su1975]: https://healthdata.gov/d/xxkv-yyt6
[su2015]: https://healthdata.gov/d/ed5d-bpw5
[su2016prog]: https://healthdata.gov/d/wtri-ceqa
[su2016fac]: https://healthdata.gov/d/mbah-sf2h
[su2017]: https://healthdata.gov/d/imky-7e98
[su2018]: https://healthdata.gov/d/3uqn-u879
[su2019]: https://healthdata.gov/d/stvm-9k3q
[su2020]: https://healthdata.gov/d/gcih-8ja6
[su2021]: https://healthdata.gov/d/b57x-hkvq
[su2022]: https://healthdata.gov/d/fyvz-fdsf
[su2023]: https://healthdata.gov/d/j5g5-ydt3
[su2024]: https://healthdata.gov/d/4p2u-z9ym
[mh2016]: https://healthdata.gov/d/8c5r-et7h
[mh2017]: https://healthdata.gov/d/8pqk-7wt7
[mh2018]: https://healthdata.gov/d/mxmm-vz2c
[mh2019]: https://healthdata.gov/d/mj9n-24tu
[mh2020]: https://healthdata.gov/d/sbxr-dd7f
[mh2021]: https://healthdata.gov/d/9uyx-aqen
[mh2022]: https://healthdata.gov/d/vyhi-q9v4
[mh2023]: https://healthdata.gov/d/e2vu-6y6k
[mh2024]: https://healthdata.gov/d/xy4t-vs86

## Catalog history check

The two HHS catalog changes for the 2024 substance use treatment directory point to the same SAMHSA landing page that returned HTTP 403. Neither supplies an attachment or product reuse terms. No data request ran. Check applicable terms and the smallest file when a new official attachment or a material change in access is verified. See the [request and verification](../research_20261203T193537Z-9fe6a610_77fc8dbccffc/supplement.md).

### Q-034 recovery pass

Deferred. The migrated 2024 directory returned HTTP 403 before revealing an Excel link or applicable notices. No historical addresses or facility services were retrieved. Wait for a publisher-confirmed attachment with notices or materially changed access. [Evidence](../research_20261203T210841Z-8a6345a0_37343e1fddc4/supplement.md).

## Owner handoff recovery

[Handoff evidence](../../../collection_records/drive/row-30-directory-leads.json). Four directory workbook names match the owner guide. Worker setup failed before any request (Git worktree add exited 128). Publisher terms and facility files were not verified. Inspect applicable directory notices and unchanged workbooks via permitted access or private staging. Keep directory editions separate from survey years. Result: Deferred.
