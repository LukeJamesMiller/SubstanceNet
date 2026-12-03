# Row 54: Census county adjacency file

**Result: Ready.** The Census Bureau public file route returned the original 2025 text file. The release index identifies 2023, 2024 and 2025 in scope, plus the preceding 2010 vintage. No owner action is needed. [Census Bureau product index][main] · [File directory][directory] · [2025 receipt](evidence/file-2025.json)

| Field | Finding |
|---|---|
| Row | 54 in [candidate sources](../../../protocols/candidate_sources.md). |
| Source | Census county adjacency file. The publisher labels it [County Adjacency File][main]. |
| Official pages | [Time-series index][main], [2010 documentation][page2010], [2023 documentation][page2023], [2024 documentation][page2024], [2025 documentation][page2025], [file directory][directory], and the Census Bureau [policies][policies], [Open Government statement][open], [download guidance][guidance], [citation policy][cite], [website robots][webrobots] and [file-host robots][filerobots]. |
| Routes | Public bulk text files. The [release inventory](#release-inventory) gives each direct address. The [time-series tabs][main] and [file directory][directory] discover the same files. No API, query form, or separate manual-only route is listed on the [product index][main] or edition pages. |
| Barrier | None. The [2025 direct file][file2025] returned data without an account, token, consent screen, or payment. The [other file headers](#release-inventory) returned HTTP 200 without credentials. |
| Terms files | See [reused policy and robots evidence](#reused-policy-and-robots-evidence) for paths, addresses, UTC times and hashes. The same Census Bureau policies and host rules apply to these public Census Bureau downloads. The [product index][main] and edition pages state no separate license or file-specific terms. This test did not use or accept Census Data API terms. |
| Terms result | **Pass: attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Citing Census Bureau Data][cite]. |
| Automated access | The [website robots file][webrobots] lists `User-agent: *` with `Disallow: /search-results.html` before named agent groups. The [file-host robots file][filerobots] has named agent groups and no matching group for `SubstanceNet-collector`. Neither bars these requests. The [download guidance][guidance] and [product index][main] state no other rule for automated public file requests. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Citing Census Bureau Data][cite]. “Conclusions drawn from any analysis of these data are the sole responsibility of the performing party.” [Citing Census Bureau Data][cite]. A prescribed file-specific citation is not stated on the [product index][main] or edition pages. Cite the U.S. Census Bureau, County Adjacency File, and the specific vintage. |
| Test fetch | GET [county_adjacency2025.txt][file2025] at `2026-12-03T04:08:45.312115+00:00`. HTTP 200. 1,062,648 bytes. UTF-8 pipe-delimited text. Original bytes: [file-2025.response](evidence/file-2025.response). SHA-256: `8233d2aed342f62eb02bae9f9002ad1d8fc6bd82d739185eba8bad832bf8fc87`. See the [receipt](evidence/file-2025.json) and [validation](#validation-and-limitations). The other editions were tested by header only. |
| Native geography | An originating county or county equivalent and a neighboring county or county equivalent. County GEOID and Neighbor GEOID combine the two-digit state FIPS code and three-digit county FIPS code. Edition pages identify [2010][page2010], [2023][page2023], [2024][page2024], [2025][page2025] and [2026][main] geography respectively. The [2025 file][file2025] has 3,235 distinct originating GEOIDs, including `01001` and Connecticut's nine planning regions `09110` through `09190`. The precise within-year geographic cutoff is not stated. |
| Area covered | The [product index][main] lists all 50 states, the District of Columbia, Puerto Rico, American Samoa, Guam, the Commonwealth of the Northern Mariana Islands and the U.S. Virgin Islands. The [2025 file][file2025] verifies all 56 jurisdictions. The territory counts are 78 in Puerto Rico, five in American Samoa, one in Guam, four in the Northern Mariana Islands and three in the U.S. Virgin Islands. Other editions were not checked row by row. |
| Native time step | Static county-pair relationships per geographic vintage. The [product index][main] lists separate file editions, not dated observations within each file. |
| First and last period | Earliest listed vintage is 2010. Latest listed vintage is 2026, outside the collection period. The [product index][main] and [file directory][directory] agree. Earlier releases are not stated. |
| Collection period held | [2023][page2023], [2024][page2024] and [2025][page2025]. Census says, “There was no release of this product between 2010 and 2023.” [Product index][main]. Thus 2010 is the preceding edition in the series. The present 2010 copy has a 2023 file modification timestamp; the original pre-2017 release date is not stated. No separate 2017–2022 editions are indicated. |
| Release schedule | The [product index][main] states that production and release resumed in 2023. The index lists a vintage each year from 2023 through 2026. A fixed month, production commitment, and publication lag are not stated. October is not supported by the reviewed evidence: the 2023–2025 file modification months were September, August and September, respectively. The [inventory](#release-inventory) distinguishes file and page dates from original release dates. |
| Revisions | Provisional or final labels and a correction policy are not stated on the [product index][main] or edition pages. A file modification timestamp is not proof of correction or first publication. |
| History kept | The [product index][main] and [file directory][directory] retain five listed editions: 2010 and 2023–2026. Whether superseded copies of a single edition are retained is not stated. |
| Suppression | No suppression rule or marker is stated on the [edition pages](#release-inventory). The [2025 notes][page2025] explicitly use blanks for adjacent-county fields when there are no adjacent counties. The [test file][file2025] has ten rows with blank Neighbor Name, Neighbor GEOID and Length, separate from 700 directed rows with a published length of `0`. |
| Definition breaks | [2024][page2024] and [2025][page2025] explicitly include shared edges and point-to-point contact. Edition notes include boundaries through water. The candidate's “Shared borders” does not imply land-only edges or positive boundary length. [2010][page2010] is tab-delimited. [2023][page2023] and [2024][page2024] are pipe-delimited and document self-pairs. [2025][page2025] drops self-pairs, retains isolated counties with blank neighbor fields, and adds shared edge length in meters, with zero for a point connection. No claim is made that the first year explicitly documenting point contact introduced it. |
| Size | The [inventory receipts](#release-inventory) total 3,294,784 bytes for 2023–2025, or 4,021,508 bytes with the preceding 2010 vintage. The largest is the 1,116,106-byte 2023 file. All files are below the 10 MB test threshold. The only file body fetched was the 2025 access test. |
| Rate limits | No numerical limit that applies to this client was stated in the [robots files][filerobots], [download guidance][guidance] or [product index][main]. The file-host crawl delays name other agents. Requests were serial. |
| Needs from Luke | None for the [passing file route][file2025]. No question number, credential, environment variable, or manual download is needed. Graph treatment, geography alignment and use of a vintage in missing years remain construction decisions. |
| Result | **Ready.** [Terms](#reused-policy-and-robots-evidence) pass and the [tested file][file2025] returned the published observations. The [older releases](#release-inventory) are inventoried and header-checked, not numerically validated. |

## Release inventory

Each linked receipt records the actual request address, UTC time, status and size or header reply. All five data requests returned HTTP 200. A Last-Modified value or a page's “Page Last Revised” is not an original publication date.

| Vintage | Publisher documentation | Direct file | Receipt and downloaded size or Content-Length | File Last-Modified (UTC date) | Page Last Revised |
|---|---|---|---|---|---|
| 2010 | [2010 documentation][page2010] | [county_adjacency2010.txt][file2010] | [HEAD](evidence/file-2010.json), 726,724 bytes | 2023-08-09 | 2025-02-12 |
| 2023 | [2023 documentation][page2023] | [county_adjacency2023.txt][file2023] | [HEAD](evidence/file-2023.json), 1,116,106 bytes | 2023-09-18 | 2023-09-28 |
| 2024 | [2024 documentation][page2024] | [county_adjacency2024.txt][file2024] | [HEAD](evidence/file-2024.json), 1,116,030 bytes | 2024-08-20 | 2024-08-21 |
| 2025 | [2025 documentation][page2025] | [county_adjacency2025.txt][file2025] | [GET](evidence/file-2025.json), 1,062,648 bytes | 2025-09-15 | 2025-09-16 |
| 2026, out of period | [Time-series index and current edition][main] | [county_adjacency2026.txt][file2026] | [HEAD](evidence/file-2026.json), 1,062,646 bytes | 2026-09-10 | 2026-09-10 |

Saved documentation receipts: [product index](evidence/page-main.json), [file directory](evidence/file-index.json), [2010 page](evidence/page-2010.json), [2023 page](evidence/page-2023.json), [2024 page](evidence/page-2024.json), and [2025 page](evidence/page-2025.json). Each receipt points to its unmodified response and records the SHA-256 hash.

## Reused policy and robots evidence

The agency policies and robots rules were already captured for [row 4](../../row_04/record.md) on the same two hosts. The saved bytes were checked against those receipts. They apply to the Census Bureau's public file route, not to a Census Data API agreement.

| Saved file | Address | Retrieved (UTC) | SHA-256 |
|---|---|---|---|
| [census-robots.txt](../../row_04/evidence/census-robots.txt) | [Website robots][webrobots] | 2026-12-02T22:12:16+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [files-robots.txt](../../row_04/evidence/files-robots.txt) | [File-host robots][filerobots] | 2026-12-02T22:12:16+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [policies.html](../../row_04/evidence/policies.html) | [Census Bureau policies][policies] | 2026-12-02T22:12:31+00:00 | `adc7bdb0071b359cebe92198be11b076a8639fc1e63b113fbd1648b0515d1120` |
| [open-gov.html](../../row_04/evidence/open-gov.html) | [Open Government][open] | 2026-12-02T22:12:37+00:00 | `d8684ec0f949327dd39e0484ab9c006a875df6002a886a44fb8b8c1e96d4a2f7` |
| [open-data.html](../../row_04/evidence/open-data.html) | [Open data guidance][guidance] | 2026-12-02T22:12:35+00:00 | `6874410fc776c7291eb01a1ee7a2847930c9703d1200978c8ab67fe487d5aaf9` |
| [citation.html](../../row_04/evidence/citation.html) | [Citing Census Bureau Data][cite] | 2026-12-02T22:12:38+00:00 | `799b93deac114ef8cf7388545b0b17cd9f210004ff3674cde173df33c710361c` |

## Validation and limitations

The [2025 text file][file2025] has 18,968 records after the five-field header. Of these, 18,958 are unique directed adjacency records. Each has a reverse record with the same published length. There are no self-pairs. The ten remaining records have no neighbor. The check treated every GEOID as text and verified the leading zero in Autauga County `01001`. It made no undirected graph or geographic crosswalk. The other editions' self-pair convention is based on publisher documentation, not numerical checks.

The [request program](probe.py) used the required User-Agent and reused matching robots rules. The initial shell command using `python` did not start because the executable was absent. The requests then ran under `python3`. The initial content check with an ASCII decoder failed on a non-ASCII byte. Strict UTF-8 decoding and the structural checks passed without changing the original file. See the [check program](check.py) and [check output](checks.txt).

All 24 fields are present. The record cites publisher addresses or identifies unstated facts. Saved policy and data bodies have receipts, hashes and size checks. Terms passed before the test data GET. No body exceeded 10 MB. No owner question is required for this row. The global access record and summary counts are the coordinator's check, not a worker result.

If selected, verify the original 2010 release date if the Census Bureau provides a dated first-release notice. Verify edition-specific geography, relationship conventions and row shapes in the older files before building any edges. Do not treat current file timestamps or a later vintage as measurements for missing years.

[main]: https://www.census.gov/geographies/reference-files/time-series/geo/county-adjacency.html
[page2010]: https://www.census.gov/geographies/reference-files/2010/geo/county-adjacency.html
[page2023]: https://www.census.gov/geographies/reference-files/2023/geo/county-adjacency.html
[page2024]: https://www.census.gov/geographies/reference-files/2024/geo/county-adjacency.html
[page2025]: https://www.census.gov/geographies/reference-files/2025/geo/county-adjacency.html
[directory]: https://www2.census.gov/geo/docs/reference/county_adjacency/
[file2010]: https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2010.txt
[file2023]: https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2023.txt
[file2024]: https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2024.txt
[file2025]: https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2025.txt
[file2026]: https://www2.census.gov/geo/docs/reference/county_adjacency/county_adjacency2026.txt
[policies]: https://www.census.gov/about/policies.html
[open]: https://www.census.gov/about/policies/open-gov.html
[guidance]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
