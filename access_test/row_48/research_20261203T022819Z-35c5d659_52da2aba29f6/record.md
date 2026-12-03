# Row 48: CDC Social Vulnerability Index

| Field | Finding |
|---|---|
| Row | 48. [Candidate list](../../../protocols/candidate_sources.md). |
| Source | CDC Social Vulnerability Index. [Product overview][overview]. |
| Official pages | [Product overview][overview], [file selector][download-page], [FAQ][product-faq], [map][map], [release news][news] and [2022 guide][documentation-2022]. |
| Routes | The [selector script][inventory-script] builds county CSV and geodatabase requests at `https://svi2.cdc.gov/webapi/Documents/download` using year, type, category `states_counties` and uppercased geography name. National and within-state rankings are distinct. The [interactive map][map] is a separate display. The [CDC portal map][portal-profile] describes vaccine hesitancy; it is not the county database. |
| Barrier | None apparent on the [download selector][inventory-script]; no sign-in, payment or agreement was observed. The numerical route was not tested. |
| Terms files | See the provenance table below for the [ATSDR policy lead][atsdr-policy], [ATSDR robots][atsdr-robots], [file-host robots][svi2-robots], [product notices][download-page] and [LandScan lead][landscan-site]. The policy lead returned an HTML redirect, not policy text. |
| Terms result | The LandScan input passes with attribution. The whole original CSV is subject to CDC’s substantive-content and free-source conditions. [Follow-up evidence](../research_20261203T022819Z-35c5d659_ef127aaca021/follow-up.md). |
| Automated access | [ATSDR robots][atsdr-robots] excludes `/cgi-bin/`, `/usage/`, `/jobs/`, `/gsql/` and `/CHEM/`, not the product page. The [file host][svi2-robots] returned HTML with no robots rules. The [legacy host][svi-robots] returned 404 and [LandScan robots][landscan-robots] returned 403. |
| Attribution wording | [Suggested citation][download-page]: “Centersfor Disease Control and Prevention/ Agency for Toxic Substances and Disease Registry/ Geospatial Research, Analysis, and Services Program. CDC/ATSDR Social Vulnerability Index [Insert 2022, 2020, 2018, 2016, 2014, 2010, or 2000] Database [Insert U.S. or State] . https://www.atsdr.cdc.gov/placeandhealth/svi/data_documentation_download.html Accessed on [Insert date] .” |
| Test fetch | Ready. The direct 2022 District of Columbia county CSV has one row and 158 columns. Preserve M_GROUPQ as -555555555; check its meaning against edition-specific ACS notes. National and historical coverage were not tested. [Q-026](../../../QUESTIONS.md#q-026-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_6f206b2636c4/follow-up.md). |
| Native geography | County and county equivalent; five-character combined state and county FIPS. [2022 guide][documentation-2022]. Edition-specific boundary years not fully verified. |
| Area covered | The [selector][inventory-script] distinguishes U.S. rankings and rankings within states, DC and Puerto Rico. The [FAQ][product-faq] says Puerto Rico is ranked separately and is the only territory represented. County roster not tested. |
| Native time step | [Edition-based index][product-faq], updated every two years using overlapping five-year ACS inputs in recent releases. Not an annual prevalence measurement. |
| First and last period | [Comparison table][download-page] lists 2000, 2010, 2014, 2016, 2018, 2020 and 2022. No later edition verified. |
| Collection period held | [2020 and 2022 releases][download-page] were published October 27, 2022 and May 21, 2024. 2018 is another in-scope reference year. The 2016 and 2018 original publication dates and latest release published before January 2017 were not verified. Do not equate ACS endpoint years with publication dates. |
| Release schedule | Every two years per the [FAQ][product-faq]; exact release lag is not fixed there. |
| Revisions | The [download page][download-page] records corrections to the 2022 crowding margin on December 11, 2024 and to 2020 housing burden and overall rankings. Provisional/final flags not stated. |
| History kept | Older edition labels and documentation remain on the [selector][inventory-script]. Availability of earlier uncorrected files is not stated. |
| Suppression | The [2022 documentation][documentation-2022] uses -999 for unavailable inputs or values that could not be calculated. It is excluded from later calculations; do not translate it to zero. Separate disclosure threshold not stated. |
| Definition breaks | [Edition comparison][download-page]: from 2020, below-150%-of-poverty, housing cost burden and no health insurance are theme 1 variables. Input definitions, reference populations and ranking cohorts can differ across editions. Keep the geographic comparison group and edition. |
| Size | Not stated in the [selector][inventory-script]. No data headers were requested. |
| Rate limits | Not stated on the [download page][download-page] or [file-host robots response][svi2-robots]. |
| Needs from Luke | None for the tested route. [Q-026](../../../QUESTIONS.md#q-026-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_6f206b2636c4/follow-up.md). |
| Result | Ready. The direct 2022 District of Columbia county CSV has one row and 158 columns. Preserve M_GROUPQ as -555555555; check its meaning against edition-specific ACS notes. National and historical coverage were not tested. [Q-026](../../../QUESTIONS.md#q-026-ruled). [Test evidence](../research_20261203T193537Z-9fe6a610_6f206b2636c4/follow-up.md). |

## Request evidence

The guessed FAQ, legacy download page and GIS directory returned 404. The current FAQ and selector worked. No data were downloaded. The public map script has three incidental website credentials redacted. Its [request record](evidence/map-script.request.json) distinguishes original and public hashes. The original is held in private quarantine. The table gives public sizes and hashes.

| Address | UTC | HTTP | Bytes and copy | SHA-256 |
|---|---|---|---|---|
| [atsdr-policy][atsdr-policy] | 2026-12-03T03:45:06.525701+00:00 | 200 | [253](evidence/atsdr-policy.body) | `32cd512695546b91b3c2e986c1b777dba28053e8903190ff536f337388539614` |
| [atsdr-robots][atsdr-robots] | 2026-12-03T03:44:34.131826+00:00 | 200 | [427](evidence/atsdr-robots.body) | `f3f56817574cfbf820c6fa32696bbb73c7cd408ae3ffcbbbb746472ba1eb8cc1` |
| [documentation-2016][documentation-2016] | 2026-12-03T03:45:24.227268+00:00 | 200 | [613502](evidence/documentation-2016.body) | `853f0aef57aec771a7de280180653839dd5a34ca43f3346c84961cd8047ed9c7` |
| [documentation-2022][documentation-2022] | 2026-12-03T03:45:22.204514+00:00 | 200 | [547800](evidence/documentation-2022.body) | `4ddc0682ddcc451071766ed8ec6520fa5eedb205f60d8d66cb19456af4ddd061` |
| [download-page][download-page] | 2026-12-03T03:44:41.177495+00:00 | 200 | [57378](evidence/download-page.body) | `6ccb46a3657bd2163f6105113fbd4df9dc7976e5a61ac99714617c8be1a0e196` |
| [faq][faq] | 2026-12-03T03:44:42.540913+00:00 | 404 | [27347](evidence/faq.body) | `eaa7d90602ed5f350bd42656bced2f3b5dbb57567d36dbcca554cf25ad2ce5a2` |
| [gis-index][gis-index] | 2026-12-03T03:44:47.609601+00:00 | 404 | [103](evidence/gis-index.body) | `90b2d35cd5e08370ed20db81197dd9da1a4dbb421f71293fd5733ea49eb7b3e1` |
| [inventory-asset][inventory-asset] | 2026-12-03T03:45:07.863711+00:00 | 200 | [199](evidence/inventory-asset.body) | `524e688a27c2afced3ea96d5a7fcf76fb68586358cc16ff1e42993c539fbdd0b` |
| [inventory-script][inventory-script] | 2026-12-03T03:45:13.233811+00:00 | 200 | [6591](evidence/inventory-script.body) | `3309b668b84fda19545d9f7e76ddc6c482d98b538ca80272f3a64254a5966cff` |
| [landscan-robots][landscan-robots] | 2026-12-03T03:46:07.597279+00:00 | 403 | [111](evidence/landscan-robots.body) | `a824bc7739e226e1b40ea0f8c4e4f4c6f796fc3b4abfa6e9abe3bd119a30d938` |
| [landscan-site][landscan-site] | 2026-12-03T03:46:17.203699+00:00 | 200 | [672](evidence/landscan-site.body) | `78042037fee003dadb81dd191d16c77dd198c11ef16b84d9d012ce24a1b8a99c` |
| [map-inventory][map-inventory] | 2026-12-03T03:46:09.017751+00:00 | 200 | [195](evidence/map-inventory.body) | `551093bc4ba44c56440d8082d23077210f07637555844a6c8d90b74707f5f63a` |
| [map-script][map-script] | 2026-12-03T03:46:18.570512+00:00 | 200 | [3151497](evidence/map-script.sanitized.js) | `9d90dafd720724d4b0eece6a6253a7224810b3fa7bc85ec28c04f539b3a260b1` |
| [map][map] | 2026-12-03T03:45:27.828323+00:00 | 200 | [44757](evidence/map.body) | `af7b3ee7a359cba34d7a19ade1db8e7121b1828f0ce63d5c29682d16f4e12fd4` |
| [news][news] | 2026-12-03T03:45:25.624990+00:00 | 200 | [47547](evidence/news.body) | `f116276efa3a0fb920ecb8878c52d7b11d89bee1b3b4a2ea4cf08c5547604a5d` |
| [overview][overview] | 2026-12-03T03:44:44.055944+00:00 | 200 | [60843](evidence/overview.body) | `ef7676784f47bfeae44cec8686a856f5c1f117182d1d70f5c1c3b83fcb1d7b5b` |
| [portal-profile][portal-profile] | 2026-12-03T03:44:59.014340+00:00 | 200 | [16007](evidence/portal-profile.body) | `28027420e8d0756b4a3812c67db652859940a38ede73b4791165376b22126e08` |
| [portal-search][portal-search] | 2026-12-03T03:44:46.154693+00:00 | 200 | [42927](evidence/portal-search.body) | `c19dd0c6544a2289c41834b1398e4015d0747489c9c279eea30f8c2bfe710a5a` |
| [product-faq][product-faq] | 2026-12-03T03:45:04.449216+00:00 | 200 | [58321](evidence/product-faq.body) | `db90730400bf6b0bdd73927ceb035301a14a8b4d0c999db59e36c605efa437a5` |
| [svi-legacy][svi-legacy] | 2026-12-03T03:44:49.006353+00:00 | 404 | [1245](evidence/svi-legacy.body) | `dc1d54dab6ec8c00f70137927504e4f222c8395f10760b6beecfcfa94e08249f` |
| [svi-robots][svi-robots] | 2026-12-03T03:44:35.482436+00:00 | 404 | [1245](evidence/svi-robots.body) | `dc1d54dab6ec8c00f70137927504e4f222c8395f10760b6beecfcfa94e08249f` |
| [svi2-robots][svi2-robots] | 2026-12-03T03:44:57.653878+00:00 | 200 | [865](evidence/svi2-robots.body) | `cc8449824c3988775213fd17d55141e55e97aff482f5ccfa2440158dcc962a07` |

[atsdr-policy]: https://www.atsdr.cdc.gov/privacy.html
[atsdr-robots]: https://www.atsdr.cdc.gov/robots.txt
[documentation-2016]: https://svi2.cdc.gov/webapi/documents/publication?filename=SVI2016Documentation_01192022
[documentation-2022]: https://svi2.cdc.gov/webapi/documents/publication?filename=SVI2022Documentation_ZCTA
[download-page]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html
[faq]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-faq.html
[gis-index]: https://gis.cdc.gov/grasp/svi/
[inventory-asset]: https://svi2.cdc.gov/data-downloads/integrate/asset.json
[inventory-script]: https://svi2.cdc.gov/data-downloads/assets/main-DVz7aho5.js
[landscan-robots]: https://landscan.ornl.gov/robots.txt
[landscan-site]: https://landscan.ornl.gov/
[map-inventory]: https://svi2.cdc.gov/asset.json?v=20260512
[map-script]: https://svi2.cdc.gov/assets/index-Bbb1Geb4.js
[map]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-interactive-map.html
[news]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-news-updates.html
[overview]: https://www.atsdr.cdc.gov/place-health/php/svi/index.html
[portal-profile]: https://data.cdc.gov/api/views/ypqf-r5qs.json
[portal-search]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=Social%20Vulnerability%20Index&limit=50
[product-faq]: https://www.atsdr.cdc.gov/place-health/php/svi/svi-frequently-asked-questions-faqs.html
[svi-legacy]: https://svi.cdc.gov/svi-data-documentation-download.html
[svi-robots]: https://svi.cdc.gov/robots.txt
[svi2-robots]: https://svi2.cdc.gov/robots.txt

## Latest route check

Oak Ridge National Laboratory’s CC BY 4.0 notice covers the dated LandScan inputs for the 2016–2022 editions. Daytime population is included but not used for ranking. The OSTI 2021 leads returned 404 and a redirect; earlier probes returned unrelated articles. DataCite robots returned 404 and the hosted service robots returned 403. The first ArcGIS search had no match. The CDC-published layer permits reuse of the data but Esri restricts systematic retrieval. No county data were requested. After a ruling on CDC’s direct-file conditions, test the 2022 District of Columbia CSV if authorized. [Follow-up evidence](../research_20261203T022819Z-35c5d659_ef127aaca021/follow-up.md).
