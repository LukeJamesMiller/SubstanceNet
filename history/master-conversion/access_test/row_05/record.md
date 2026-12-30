# HUD Continuum of Care boundary files

**Ready on HUD's GIS server.** The [Community Assessment Reporting Tool][cart-layer] returns Continuum of Care polygons for multiple vintages. [Community Planning and Development Maps][cpd-layer] returns them for one year. The HUD Exchange now has [confirmed national ZIP addresses for 2023, 2024 and 2025](#later-national-archives). Each is larger than 10 MB. The headers establish availability and advertised size. [Q-007](../../QUESTIONS.md#q-007-ruled) authorizes access, use and public redistribution of these three archives. Their contents were not downloaded or validated.

| Field | Finding |
|---|---|
| Row | [5 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [HUD Continuum of Care boundary files](../../protocols/candidate_sources.md#geography). The unit published by HUD is a grantee area, not its intersection with counties. See the [polygon schema][cart-layer]. |
| Official pages | HUD's [program page][community], [competition page][competition], [current catalog][catalog] and [earlier public data listing][old-catalog]. The [Open Data Division][hudopen] links the [Community Assessment Reporting Tool][cart-home] and [Community Planning and Development Maps][cpd-home]. See the [HUD service directory][egis-index], the [FY 2024 HUD item][item], the [terms and documentation](#terms-and-documentation) and the [discovery request log](requests/discovery.json) for exact addresses. |
| Routes | **API:** layer 4 of the [Community Assessment Reporting Tool][cart-layer] and layer 4 of [Community Planning and Development Maps][cpd-layer]. Both expose a `query` operation that returns the polygon coordinates. **Historical bulk files:** the [HUD165 catalog entry][old-catalog] points both “CoC GIS Shapefiles” and its mapping toolkit to the [same file index][exchange]. The index returned HTTP 404 on the droplet. Luke found the [three national links](#later-national-archives) there in his browser. **Hosted API and bulk exports:** HUD lists an [ArcGIS Online feature service][hosted] and [nine download formats](#hosted-routes) for FY 2024. No hosted data were downloaded. |
| Barrier | None for the [two HUD GIS APIs](#data-requests). No sign-in for the [three ZIP headers](#later-national-archives). The [HUD Exchange index][exchange] and [policy page][exchange-policy] returned 404 on the droplet. These are documentation gaps. [Q-007](../../QUESTIONS.md#q-007-ruled) requires no browser copy, credential or further permission for the three archives. The hosted routes face platform terms, not a missing HUD password. The [service host's robots request](evidence/services.arcgis.com-robots.txt.json) also returned 403. |
| Terms files | See [terms and documentation](#terms-and-documentation) for the address, time and hash of each body. HUD's [Web Publication Standards][hud-pub] cover HUD websites. Both HUD services publish empty `licenseInfo` fields ([Community Assessment Reporting Tool][cart-info], [Community Planning and Development Maps][cpd-info]). The two service metadata documents also have empty `useLimit` elements. The inaccessible [HUD Exchange index][exchange] could not be checked for product-specific notices. See the [December 3 documentation replies](#later-national-archives). |
| Terms result | **HUD GIS server: pass, public domain.** “As a rule, all content--including written materials and graphics--on HUD's Internet websites is in the public domain. Anyone can use or link to any material written or created for HUD's Internet websites.” [HUD Web Publication Standards, section D][hud-pub]. No exception was posted on either layer. **Hosted route: not used.** The [Esri service terms][esri-web] limit external use to noncommercial purposes unless otherwise specified. HUD's [hosted item notice][item] disclaims warranties. It does not expressly lift the platform restriction. See [hosted routes](#hosted-routes). This is not a noncommercial restriction on the independent HUD server. **2023, 2024 and 2025 national archives: authorized by [Q-007](../../QUESTIONS.md#q-007-ruled).** The [HUD standards][hud-pub] give the general reuse rule. No file-specific license was verified: the [policy page and index returned HTTP 404](#later-national-archives). The approval is Luke’s ruling, not a license inferred from those replies. It does not extend to the hosted Esri service. |
| Automated access | On `egis.hud.gov`, [robots.txt][egisrobots] returned 404. That host sets no robots rule under [Q-002](../../QUESTIONS.md#q-002-ruled). The [layer description][cart-layer] lists `Map,Query,Data`; the HUD policies state no prohibition on these queries. Both [HUD Exchange robots replies](#later-national-archives) were 404: no robots rule on either host. Any file-specific automation terms are not stated in the replies. For hosted services [Esri section 2.3][esri-web] prohibits “manually or systematically harvest information contained within the Service”. Both Hub robots policies state `User-agent: *` and `Crawl-delay: 60` ([HUD Hub][hubrobots], [ArcGIS Hub][mainhubrobots]). No requests followed the robots requests on those two hosts. [The separate feature-service host][servicerobots] returned 403, not a robots prohibition under [Q-002](../../QUESTIONS.md#q-002-ruled). The platform terms still apply. |
| Attribution wording | The [HUD standards][hud-pub], [Community Assessment Reporting Tool metadata][cart-metadata-srv] and [Community Planning and Development Maps metadata][cpd-metadata-srv] state no required citation for the direct polygon responses. For use of Esri Services: “Proper attribution to Esri must be given for any use of the Services.” [Esri section 2.2][esri-web]. The [FY 2024 item's][item] `accessInformation` is empty. For the national archives, credit the U.S. Department of Housing and Urban Development, identify the archive year and cite its [official file address](#later-national-archives). This is a project citation, not prescribed wording. No file-specific citation could be read from the [HUD Exchange pages](#later-national-archives). Do not imply HUD endorsement. |
| Test fetch | Two one-feature queries: [2016 District of Columbia][cart-dc] (24,569 bytes) and [2022 District of Columbia][cpd-dc] (254,166 bytes). Both HTTP 200; both contain coordinates, not map images. Six small attribute or summary responses verify the inventory. [Data requests](#data-requests) gives the requests, times, formats, hashes and paths. The [2023, 2024 and 2025 HEAD replies](#later-national-archives) all returned HTTP 200. No archive body, hosted export, national polygon response or county overlay was fetched. |
| Native geography | Continuum of Care grantee polygon. HUD's [dictionary in the federal metadata][item-metadata] defines `COCNUM` using the two-letter state abbreviation, a hyphen and three digits. [Both samples](#data-requests) return `DC-500`, `COCNAME`, and spatial reference `wkid=102100`, `latestWkid=3857`. There are multiple rings in one record. Not county FIPS. The [schemas][cart-layer] do not state a year of county definitions. |
| Area covered | In the [HUD query for `YEAR='2022'`][cart-states], `STUSAB` has 53 distinct values: all 50 state abbreviations, DC, PR and `ZZ`. The [query for that last label][cart-zz] returned `COCNUM=ZZ-999` and a null name. It is not evidence for any particular territory. AS, GU, MP and VI are not separate state labels in that reply. Per-territory polygon coverage for every edition is not stated. The [FY 2024 metadata][item-metadata] says United States of America and reports an extent, not a list of covered jurisdictions. |
| Native time step | Annual grantee-area boundary vintage. The [HUD165 listing][catalog] describes areas by year; the [FY 2024 metadata][item-metadata] states “Annually”. In the [historical layer][cart-layer], `YEAR` and `VINTAGE_DATE` are separate fields. Neither is a month of observation. |
| First and last period | Verified on the [historical API][cart-years]: `YEAR` 2013 through 2022. The [latest `VINTAGE_DATE`][cart-vintages] is January 1, 2023, on records **labeled 2022**. [Community Planning and Development Maps][cpd-years] holds `YEAR=2022` only. The [national file addresses](#later-national-archives) carry year labels through 2025. The [FY 2024 metadata][item-metadata] describe one edition independently. The first-ever release is not stated in the [catalog][catalog]. |
| Collection period held | [Historical inventory][cart-vintages]: 2017, 2018, 2019, 2020, 2021 and 2022 year labels; 2022 has two vintages. Latest preceding vintage: January 1, 2016 (`YEAR=2016`). See the [counts by vintage](#counts-by-vintage). `VINTAGE_DATE` is not a publication timestamp. The [HUD Exchange national file names](#later-national-archives) add 2023, 2024 and 2025. Their internal dates and geographic coverage were not inspected. FY 2024 is described [separately][item]. No later year has been filled from an earlier one. |
| Release schedule | [Federal metadata][item-metadata] gives annual maintenance. The [catalog][catalog] has modification time August 19, 2025 on an item describing FY 2024. The [HUD competition][competition] is annual. An exact boundary publication date or fixed lag after the competition is not stated. |
| Revisions | Both versions of `YEAR=2022` are served: [383 features with a January 2022 vintage and 384 with a January 2023 vintage][cart-vintages]. HUD does not say that one corrects or supersedes the other. The [FY 2024 metadata][item-metadata] describes progress as “In work”. No provisional/final designation or revision policy for the two [HUD GIS layers][cpd-layer] is stated. |
| History kept | The [historical layer][cart-years] retains ten distinct year labels. The [other HUD layer][cpd-years] exposes one. Their retention policies are not stated. The [three HUD Exchange archive headers](#later-national-archives) show that the later files coexist. Their retention policy is not stated. The [search within HUD’s organization][search] on ArcGIS Online returned 19 item descriptions, not an annual national file index. |
| Suppression | No count threshold or suppression marker for a boundary is stated in either [HUD schema][cart-layer] or the [FY 2024 metadata][item-metadata]. The [null name for `ZZ-999`][cart-zz] is not documented as a suppression marker. It was not given a state or replaced with a name. |
| Definition breaks | No nationwide rule change or cross-vintage equivalence table is stated in the [service metadata][cart-metadata-srv] or [FY 2024 metadata][item-metadata]. Feature counts change across vintages. The two [sample responses](#data-requests) differ in schema and geometry detail; they come from different services and years. That comparison cannot date a national method change. |
| Size | For planning only, **about 0.95 GB** of service storage for the 3,118 relevant historical features **if** average storage per feature were the same as in the [FY 2024 item][item] (118,202,368 bytes / [387 polygons][item-metadata]). This is not a measured JSON or ZIP transfer size. Actual collection bytes for the historical service: not stated. The APIs return a response per query, not fixed annual files. The larger of the two [one-feature replies][cpd-dc] was 254,166 bytes. The [three later national ZIP files](#later-national-archives) total **94,033,106 bytes**. Largest measured file: 33,380,391 bytes for 2024. Do not equate archive bytes with hosted service storage. |
| Rate limits | No numerical request frequency stated in the two HUD schemas. The [Community Assessment Reporting Tool layer][cart-layer] gives `maxRecordCount=2728`; the [Community Planning and Development Maps layer][cpd-layer] gives `maxRecordCount=1000`. These are response count limits, not requests per second. The two Hub hosts state a [60-second crawl delay][hubrobots]. No rate is stated in the [HUD Exchange replies](#later-national-archives). |
| Needs from Luke | None on the two [HUD GIS routes](#data-requests). Luke supplied the archive addresses under [Q-003](../../QUESTIONS.md#q-003-ruled). [Q-007](../../QUESTIONS.md#q-007-ruled) approves the three archives without further permission or a manual copy of the notices. No registration, payment, credential, terms acceptance or manual download is needed. |
| Result | **Ready.** Two [direct HUD routes](#data-requests) pass and require nothing from Luke. The three [later file addresses](#later-national-archives) passed the required header test. [Q-007](../../QUESTIONS.md#q-007-ruled) clears those files for use and public redistribution. This route assessment does not select a source for collection ([Q-001](../../QUESTIONS.md#q-001-ruled)). |

## Later national archives

Luke found the national boundary files on the [HUD Exchange GIS Tools page][exchange] in a browser on December 2, 2026 ([Q-003](../../QUESTIONS.md#q-003-ruled)). The [header probe](probe_national_files.py) tested those exact addresses. All three responded without credentials or redirects. They declared `Content-Type: application/zip`. Each exceeds 10,000,000 bytes. The probe sent no GET or range request for any archive. No ZIP body was saved. The lengths below are `Content-Length` values, not estimates based on the HUD GIS service. The hashes in the HEAD records are for zero response-body bytes, not for the archives.

| Year on file | National archive | Header reply | UTC | HTTP | File bytes |
|---|---|---|---|---:|---:|
| 2023 | <https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2023.zip> | [HEAD](requests/q003-2023.json) | 2026-12-03T00:01:46+00:00 | 200 | 30,237,928 |
| 2024 | <https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2024.zip> | [HEAD](requests/q003-2024.json) | 2026-12-03T00:01:47+00:00 | 200 | 33,380,391 |
| 2025 | <https://files.hudexchange.info/resources/documents/CoC_GIS_National_Boundary_2025.zip> | [HEAD](requests/q003-2025.json) | 2026-12-03T00:01:48+00:00 | 200 | 30,414,787 |

[HUD's catalog entry HUD165][catalog] names HUD as the publisher and points to the GIS Tools index. The [HUD Departmental Web Policies and Web Management Structure][hud-govern] state: “All official HUD web pages--including those that reside on outside servers--must adhere to all HUD web policies and publication standards and all policies and standards defined by the OCIO.” The [Web Publication Standards][hud-pub] give a general public-domain rule but also allow material with separate notices. The catalog entry does not give a license for the three ZIP files. Neither the [policy page][exchange-policy] nor the [file index][exchange] returned readable notices to the probe. No terms were accepted. [Q-007](../../QUESTIONS.md#q-007-ruled) supplies the authority to use and republish the three identified files. It does not establish the text of the unread notices. If row 5 is selected for collection, retrieve each whole archive from its recorded address, hash the original bytes and inspect its contents and accompanying notices then. Until then, internal dates, polygon coverage and archive hashes remain unverified.

All four GETs below returned HTTP 404. Under [Q-002](../../QUESTIONS.md#q-002-ruled) neither robots reply sets a rule. On the web host all three error bodies matched the [earlier error page](requests/exchange-robots.json) with a form-token field. Only their request records were retained. The file host returned a short error message. Its [saved body](evidence/q003-file-robots.txt) and [sidecar](evidence/q003-file-robots.txt.json) are not a terms document.

| GET | Request record | UTC | Reply bytes | SHA-256 of reply |
|---|---|---|---:|---|
| <https://www.hudexchange.info/robots.txt> | [GET](requests/q003-web-robots.json) | 2026-12-03T00:01:32+00:00 | 26,162 | `0db96845f2aa80f56429d8a3258a6ce86a6b2fe9602d5df1ee2d676c05052454` |
| <https://files.hudexchange.info/robots.txt> | [GET](requests/q003-file-robots.json) | 2026-12-03T00:01:33+00:00 | 38 | `4b514fb988fff8c317dd2ad84f1f42e1f37f8cb16d62f0ddc88eb1c99ca68a18` |
| <https://www.hudexchange.info/website-privacy-policies/> | [GET](requests/q003-policy.json) | 2026-12-03T00:01:39+00:00 | 26,162 | `0db96845f2aa80f56429d8a3258a6ce86a6b2fe9602d5df1ee2d676c05052454` |
| <https://www.hudexchange.info/programs/coc/gis-tools/> | [GET](requests/q003-index.json) | 2026-12-03T00:01:41+00:00 | 26,162 | `0db96845f2aa80f56429d8a3258a6ce86a6b2fe9602d5df1ee2d676c05052454` |

## Counts by vintage

HUD's [server-side counts][cart-vintages] count feature records, not unique grantees. Dates below are the UTC dates of HUD's millisecond `VINTAGE_DATE` values. The [year-only counts][cart-counts] independently total 767 for 2022. No record was deduplicated.

| `YEAR` | `VINTAGE_DATE` | Feature records | Relation to the collection interval |
|---|---|---:|---|
| 2013 | 2013-01-01 | 409 | Earlier |
| 2014 | 2014-01-01 | 409 | Earlier |
| 2015 | 2015-01-01 | 397 | Earlier |
| 2016 | 2016-01-01 | 399 | Latest preceding vintage |
| 2017 | 2017-01-01 | 396 | In interval |
| 2018 | 2018-01-01 | 393 | In interval |
| 2019 | 2019-01-01 | 394 | In interval |
| 2020 | 2020-01-01 | 384 | In interval |
| 2021 | 2021-01-01 | 385 | In interval |
| 2022 | 2022-01-01 | 383 | In interval |
| 2022 | 2023-01-01 | 384 | In interval; year label unchanged |

## Hosted routes

HUD's [catalog][catalog] links a [landing page][hub] and [feature service][hosted] for item `c930d736b1764c259371fc7111e02740`. The [older inventory][old-catalog] links the [ArcGIS Hub listing][olderhub]. These are HUD-published routes, not mirrors. The FY 2024 [item notice][item] reads:

> HUD and the dataset and metadata authors assume no responsibility for the use or misuse of the dataset. No warranty, expressed or implied is made with regard to the accuracy of the spatial accuracy, and no liability is assumed by the U.S. Government in general, the dataset creators or the U.S. Department of Housing and Urban Development specifically, as to the spatial or attribute accuracy of the data.

[Esri section 2.2][esri-web] says: “You may download, view, copy, and print Services available on Esri Web sites solely for your own internal purposes, or for your own noncommercial external purposes unless otherwise specified.” Section 2.6 also grants end users access to shared data subject to the publisher's terms. These provisions are not an unrestricted redistribution grant for an export. The noncommercial service route does not pass the terms table. No paid license or permission was sought. The grant for HUD's own website was not carried over to the platform.

The catalog advertises the following exports for layer 0. A spreadsheet alone does not establish access to polygon geometry. None of the exports was requested.

- [CSV](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/csv?layers=0)
- [Shapefile](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/shapefile?layers=0)
- [GeoJSON](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/geojson?layers=0)
- [KML](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/kml?layers=0)
- [File Geodatabase](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/filegdb?layers=0)
- [Feature Collection](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/featureCollection?layers=0)
- [Excel](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/excel?layers=0)
- [GeoPackage](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/geoPackage?layers=0)
- [SQLite Geodatabase](https://hudgis-hud.opendata.arcgis.com/api/download/v1/items/c930d736b1764c259371fc7111e02740/sqlite?layers=0)

## Data requests

All eight were GET requests to `egis.hud.gov`. All returned HTTP 200. All eight bodies parse as JSON. The two one-feature requests specified `outFields=*` and requested native geometry. The other six requested no geometry. In both responses the `SHAPE` field is represented by `geometry`, not a scalar attribute. The 2016 polygon has 67 attributes and 394 coordinate pairs in 12 closed rings. The 2022 polygon has 63 attributes and 6,065 pairs in 88 closed rings. Neither request applied a simplification, a county overlay or a change of coordinate system.

| Request | Saved response | UTC | Bytes | SHA-256 |
|---|---|---|---:|---|
| [cart-dc][cart-dc] | [JSON](evidence/cart-dc.txt) | 2026-12-02T22:27:10+00:00 | 24,569 | `d15e7141bf83fb1513f0f7c8bdf52651f6a487b71ea075493ca5747b6085a684` |
| [cpd-dc][cpd-dc] | [JSON](evidence/cpd-dc.txt) | 2026-12-02T22:27:11+00:00 | 254,166 | `90e0fef81448b0e7b52b3e46ccc02d8b976ba6759c8fd24d112e4a3de29ee064` |
| [cart-years][cart-years] | [JSON](evidence/cart-years.txt) | 2026-12-02T22:26:34+00:00 | 725 | `f81c22d22354f5d19f9463b5361e5c7ea2ba1c753945a5880936ac3df51f48e5` |
| [cpd-years][cpd-years] | [JSON](evidence/cpd-years.txt) | 2026-12-02T22:26:34+00:00 | 257 | `e4c96d24cf86dbd1fbc66665ae7563ecc6e353548fe4f053986f96a7e2a002a8` |
| [cart-counts][cart-counts] | [JSON](evidence/cart-counts.txt) | 2026-12-02T22:27:11+00:00 | 719 | `cbd78051ed533b3f52aac746038127f166c76178deb3495b6584e3993c043a5a` |
| [cart-vintages][cart-vintages] | [JSON](evidence/cart-vintages.txt) | 2026-12-02T22:27:21+00:00 | 1,201 | `219b3083603c12ac300114e0a335f37a7b2519df13f3ca5d6f2f952f0bab5ba7` |
| [cart-states][cart-states] | [JSON](evidence/cart-states.txt) | 2026-12-02T22:27:11+00:00 | 1,809 | `3675c9a58f961fa2572b2e94cba2123a96a68b26d7f3cd7f9486ace6e49b4319` |
| [cart-zz][cart-zz] | [JSON](evidence/cart-zz.txt) | 2026-12-02T22:27:21+00:00 | 312 | `46c6d27ee1b28cb353c988ae723d6815736b59b4c0c99b60d23d2af3554ecbea` |

## Terms and documentation

Each saved body has a sibling JSON file with its exact request and digest. Agency-wide HUD policies read in the preceding work unit are linked rather than copied. A 404 is not a robots file. For the HUD Exchange robots address, only the [reply metadata](requests/exchange-robots.json) was retained: the HTML error page included a form-token field. The other unsuccessful robots replies below are their original error bodies. The HUD program and GIS directory discovery requests, including the two layer-metadata 404s, are recorded [separately](requests/discovery.json).

| Saved body | Address | UTC | SHA-256 |
|---|---|---|---|
| [cart-home.txt](evidence/cart-home.txt) | <https://egis.hud.gov/cart/> | 2026-12-02T22:25:53+00:00 | `7b481f5765d707175f5869cb76757ff39339be841a8edeef45f2919cfd903ed8` |
| [cart-info.txt](evidence/cart-info.txt) | <https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/info/iteminfo?f=pjson> | 2026-12-02T22:25:33+00:00 | `6c2e32218b441cb8364582c67f75a2ec07adba61578d43d204ed1434fed00a41` |
| [cart-layer.txt](evidence/cart-layer.txt) | <https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4?f=pjson> | 2026-12-02T22:25:33+00:00 | `cf58613d4c2af5cdb2174948cfd3886d119b85c4237b546731c869a6a842f2a0` |
| [cart-metadata-srv.txt](evidence/cart-metadata-srv.txt) | <https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/info/metadata> | 2026-12-02T22:25:52+00:00 | `cd746fddc63794f68c918a8801f7c8fffea80c48563f1704ed7ec355f97159eb` |
| [cpd-info.txt](evidence/cpd-info.txt) | <https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/info/iteminfo?f=pjson> | 2026-12-02T22:25:33+00:00 | `b7e2d14142f6bdcef8c878470d7613f3eba0c547bfad29672667884f3134781d` |
| [cpd-layer.txt](evidence/cpd-layer.txt) | <https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4?f=pjson> | 2026-12-02T22:25:32+00:00 | `004d2b1da290fc17d9a9e4e039c420d713372065adeaf5a41858971439390b40` |
| [cpd-metadata-srv.txt](evidence/cpd-metadata-srv.txt) | <https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/info/metadata> | 2026-12-02T22:25:52+00:00 | `60bb40265cc12ee2a80f7b2c2cd804b3e3a2e1cd6b636faec701de8bc190bc48` |
| [egis-robots.txt](evidence/egis-robots.txt) | <https://egis.hud.gov/robots.txt> | 2026-12-02T22:25:05+00:00 | `dc1d54dab6ec8c00f70137927504e4f222c8395f10760b6beecfcfa94e08249f` |
| [esri-robots.txt](evidence/esri-robots.txt) | <https://www.esri.com/robots.txt> | 2026-12-02T22:24:19+00:00 | `28fa8caae9c3a31d88bf928640549fecde393cd2cd4f7ddefc8e9a87f8176015` |
| [esri-web.html](evidence/esri-web.html) | <https://www.esri.com/en-us/legal/terms/web-site-service> | 2026-12-02T22:24:28+00:00 | `6806f615adf3ad84067448b82ce137b66ba43d3c1369e2e1a4f58c70157aa5ed` |
| [files.hudexchange.info-robots.txt](evidence/files.hudexchange.info-robots.txt) | <https://files.hudexchange.info/robots.txt> | 2026-12-02T22:24:27+00:00 | `4b514fb988fff8c317dd2ad84f1f42e1f37f8cb16d62f0ddc88eb1c99ca68a18` |
| [grantee-area-item.txt](evidence/grantee-area-item.txt) | <https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740?f=pjson> | 2026-12-02T22:23:56+00:00 | `9c36334637ceefd624bbae29fbbd8f1fe48368de6c78fbf6f735e86548beed60` |
| [grantee-area-metadata.xml](evidence/grantee-area-metadata.xml) | <https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740/info/metadata/metadata.xml?format=default> | 2026-12-02T22:23:56+00:00 | `6b43f256da8576c5e9afb34523ba997afd3cbfc5f4557cc012bcf49c90d33838` |
| [hub.arcgis.com-robots.txt](evidence/hub.arcgis.com-robots.txt) | <https://hub.arcgis.com/robots.txt> | 2026-12-02T22:23:45+00:00 | `e83a815ece15a079d371a8835c244628c1f06ef923da1fe41cd5b27efc0eee4b` |
| [hud-govern.pdf](evidence/hud-govern.pdf) | <https://www.hud.gov/sites/documents/webpoliciesmgmtstructure.pdf> | 2026-12-02T22:25:54+00:00 | `27a2d9568da1953bcad8347d1ba7a635474bfd075627f595d7f8efe7cf329a9a` |
| [hud-pub.pdf](evidence/hud-pub.pdf) | <https://www.hud.gov/sites/documents/webpubstandards.pdf> | 2026-12-02T22:25:53+00:00 | `a3c7695daad70e117c64d3522fe4855e1689ccde744e7dbe88258e7cecdf12f8` |
| [hud.maps.arcgis.com-robots.txt](evidence/hud.maps.arcgis.com-robots.txt) | <https://hud.maps.arcgis.com/robots.txt> | 2026-12-02T22:24:27+00:00 | `d9da31493f06281ceebc4eaff54a0ba0cd4bc00f01217e6dbec7f084b263730d` |
| [hudgis-hud.opendata.arcgis.com-robots.txt](evidence/hudgis-hud.opendata.arcgis.com-robots.txt) | <https://hudgis-hud.opendata.arcgis.com/robots.txt> | 2026-12-02T22:23:45+00:00 | `af6ad6ac164107f755d1ec33a6e489f74f42fd0ce749d1a27b34f51537cd79e2` |
| [services.arcgis.com-robots.txt](evidence/services.arcgis.com-robots.txt) | <https://services.arcgis.com/robots.txt> | 2026-12-02T22:23:44+00:00 | `82e45382e7d625da9fd553fe7ffad1cc3723573f619e00b822f856bfa7919749` |
| [www.arcgis.com-robots.txt](evidence/www.arcgis.com-robots.txt) | <https://www.arcgis.com/robots.txt> | 2026-12-02T22:23:45+00:00 | `d9da31493f06281ceebc4eaff54a0ba0cd4bc00f01217e6dbec7f084b263730d` |
| [hud-data-robots.txt](../row_04/evidence/hud-data-robots.txt) | <https://data.hud.gov/robots.txt> | 2026-12-02T22:16:22+00:00 | `e10aa5cfb3a2675cfb50f056b3c0b1b08e96f4ed5da21c4a7744773374e35fbe` |
| [hud-open-data.html](../row_04/evidence/hud-open-data.html) | <https://data.hud.gov/open_data.html> | 2026-12-02T22:16:35+00:00 | `51e8e774b42a574f58c848558316240d5ea9bc02d7e0c0ff5f12081b48a27ca4` |
| [hud-privacy.html](../row_04/evidence/hud-privacy.html) | <https://www.hud.gov/aboutus/privacy-policy> | 2026-12-02T22:15:05+00:00 | `8af412794ba219539bed1f29fe1c1d833828c7b6fff8979f59abc206cb59e50e` |
| [hud-web-management.html](../row_04/evidence/hud-web-management.html) | <https://www.hud.gov/contactus/webmanagement> | 2026-12-02T22:16:22+00:00 | `91071b72cb553feeffd86f85bdf2b346f07435ed31acb7894e4e4835b581759b` |
| [hud-policy-robots.txt](../row_04/evidence/hud-policy-robots.txt) | <https://www.hud.gov/robots.txt> | 2026-12-02T22:14:46+00:00 | `773fb8d35bb9a39d35335ee6db8dc5c912d2aacbfb823152d9c61cd647dd902d` |

[cart-counts]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=1%3D1&groupByFieldsForStatistics=YEAR&outStatistics=%5B%7B%22statisticType%22%3A%22count%22%2C%22onStatisticField%22%3A%22OBJECTID%22%2C%22outStatisticFieldName%22%3A%22FEATURES%22%7D%5D&returnGeometry=false&f=json
[cart-dc]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=COCNUM%3D%27DC-500%27+AND+YEAR%3D%272016%27&outFields=%2A&returnGeometry=true&resultRecordCount=1&f=json
[cart-home]: https://egis.hud.gov/cart/
[cart-info]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/info/iteminfo?f=pjson
[cart-layer]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4?f=pjson
[cart-metadata-srv]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/info/metadata
[cart-states]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=YEAR%3D%272022%27&outFields=STUSAB&returnDistinctValues=true&returnGeometry=false&f=json
[cart-vintages]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=1%3D1&groupByFieldsForStatistics=YEAR%2CVINTAGE_DATE&outStatistics=%5B%7B%22statisticType%22%3A%22count%22%2C%22onStatisticField%22%3A%22OBJECTID%22%2C%22outStatisticFieldName%22%3A%22FEATURES%22%7D%5D&returnGeometry=false&f=json
[cart-years]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=1%3D1&outFields=YEAR&returnDistinctValues=true&returnGeometry=false&f=pjson
[cart-zz]: https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=YEAR%3D%272022%27+AND+STUSAB%3D%27ZZ%27&outFields=COCNUM%2CCOCNAME&returnDistinctValues=true&returnGeometry=false&f=json
[catalog]: https://data.hud.gov/data.json
[community]: https://www.hud.gov/hud-partners/community-coc
[competition]: https://www.hud.gov/hud-partners/coc-program-competition
[cpd-dc]: https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4/query?where=COCNUM%3D%27DC-500%27+AND+YEAR%3D%272022%27&outFields=%2A&returnGeometry=true&resultRecordCount=1&f=json
[cpd-home]: https://egis.hud.gov/cpdmaps/
[cpd-info]: https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/info/iteminfo?f=pjson
[cpd-layer]: https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4?f=pjson
[cpd-metadata-srv]: https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/info/metadata
[cpd-years]: https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4/query?where=1%3D1&outFields=YEAR&returnDistinctValues=true&returnGeometry=false&f=pjson
[egis-index]: https://egis.hud.gov/arcgis/rest/services?f=pjson
[egisrobots]: https://egis.hud.gov/robots.txt
[esri-web]: https://www.esri.com/en-us/legal/terms/web-site-service
[exchange]: https://www.hudexchange.info/programs/coc/gis-tools/
[exchange-policy]: https://www.hudexchange.info/website-privacy-policies/
[hosted]: https://services.arcgis.com/VTyQ9soqVukalItT/arcgis/rest/services/Continuum_of_Care_Grantee_Areas/FeatureServer/0
[hub]: https://hudgis-hud.opendata.arcgis.com/datasets/HUD::continuum-of-care-coc-grantee-areas
[hubrobots]: https://hudgis-hud.opendata.arcgis.com/robots.txt
[hud-govern]: https://www.hud.gov/sites/documents/webpoliciesmgmtstructure.pdf
[hud-pub]: https://www.hud.gov/sites/documents/webpubstandards.pdf
[hudopen]: https://data.hud.gov/open_data.html
[item]: https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740?f=pjson
[item-metadata]: https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740/info/metadata/metadata.xml?format=default
[mainhubrobots]: https://hub.arcgis.com/robots.txt
[old-catalog]: https://www.hud.gov/sites/dfiles/Main/documents/HUDPUBLICDATASET.JSON
[olderhub]: https://hub.arcgis.com/datasets/HUD::continuum-of-care-coc-grantee-areas?selectedAttribute=Shape__Area
[search]: https://www.arcgis.com/sharing/rest/search?f=pjson&q=orgid%3AVTyQ9soqVukalItT%20AND%20%28title%3A%22Continuum%20of%20Care%22%20OR%20title%3ACoC%29&num=100
[servicerobots]: https://services.arcgis.com/robots.txt
