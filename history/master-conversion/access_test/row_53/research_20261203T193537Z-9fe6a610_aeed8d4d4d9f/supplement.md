# Row 53 — Opportunity Insights Social Capital Atlas: Q-021 follow-up

Q-021 is implemented for both documentation links. This supplement updates the [original row 53 access record](../research_20261203T022819Z-35c5d659_dd1b5a43bce0/record.md). **Recommended result: Needs Luke.** The documentation route worked. The license permits redistribution with conditions. Two conditions go beyond the project's preapproved citation and non-endorsement terms. No county CSV was requested, including headers.

## Documentation route and provenance

The [official Humanitarian Data Exchange package](https://data.humdata.org/dataset/85ee8e10-0c66-4635-b997-79b6fad44c71) links both documents. The earlier [Humanitarian Data Exchange robots receipt](../research_20261203T022819Z-35c5d659_dd1b5a43bce0/evidence/hdx-robots.json) records HTTP 202, with zero bytes and no robots rules. The [storage robots request](https://s3.us-east-1.amazonaws.com/robots.txt) returned HTTP 403 with an XML `AccessDenied` response. Under Q-002, a 4xx robots reply sets no robots rule. This was a reply for `/robots.txt`, not for either document. Both actual document requests returned HTTP 200. No document-specific rate limit or automation clause was stated in the returned license or README. The earlier general Humanitarian Data Exchange terms requests still did not return readable text.

| Step | Request receipt or unsigned request | UTC on December 3, 2026 | Result | Original bytes retained |
|---|---|---|---|---|
| Storage robots | [Receipt](evidence/storage-robots.json) | 19:47:09.396239 | HTTP 403 XML | [263 bytes](evidence/storage-robots.body) |
| Public license link | [Receipt](evidence/license-public.json) | 19:47:11.444121 | HTTP 302, 1,523-byte HTML | None. The receipt records the original body hash and size. |
| License destination | [Receipt](evidence/license-destination.json) | 19:47:14.391092 | HTTP 200 PDF | [31,736 bytes](evidence/license.pdf), SHA-256 `da52166ec629b316d94f1d87f3331b0f861f8d1204cf1eb9ddf244248e5bbcd6` |
| Public README link | [Receipt](evidence/readme-public.json) | 19:47:16.515803 | HTTP 302, 1,591-byte HTML | None. The receipt records the original body hash and size. |
| README destination | [Receipt](evidence/readme-destination.json) | 19:47:19.438964 | HTTP 200 PDF | [310,184 bytes](evidence/readme.pdf), SHA-256 `431f73ada2720112f6eea209377719a8ccac99766a44fa3d6b25ae55b2844723` |

For the license and README, the receipts identify the respective exact unsigned public request and the storage host and path. Both resolved to the corresponding document under the Humanitarian Data Exchange production filestore at `s3.us-east-1.amazonaws.com`. The signed queries were held in process memory and not saved in the receipts or printed. No raw redirect HTML was retained because it can echo the signed address. The older inventory advertised 33,178 bytes for the license. The obtained license is 31,736 bytes. The README size matches the older listing. There is no evidence here about why the license size differs.

## License and conditions

The [original Meta license](evidence/license.pdf) grants use and redistribution “with or without modification,” subject to four enumerated conditions. The [text extract](evidence/license.extract.txt) retains all of the original license wording, including the warranty disclaimer. The four conditions are:

> 1. Redistribution of the Dataset (or any portion of) must include and be subject to this License.
> 2. Neither the name of the copyright holder, nor the names of its contributors, may be used to endorse or promote products derived from this Dataset without explicit, prior written permission.
> 3. Use or redistribution of the Dataset must adhere to applicable laws and regulations.
> 4. You agree not to use the Dataset in any way (including combining the Data with other data sources) that could lead to the identification of any individual.

The non-endorsement condition is already approved. Section 4 of the [README](evidence/readme.pdf) states, “Please cite the following two publications as the source of the data:” and gives *Social Capital I: Measurement and Associations with Economic Mobility* and *Social Capital II: Determinants of Economic Connectedness*. Preserve both citations from the README or the [publisher's metadata wording](../research_20261203T022819Z-35c5d659_dd1b5a43bce0/citations.md).

The standing-rules terms table sends conditions 1 and 4 to Luke as other conditions on use or publication. The license applies to the dataset and associated documentation. Include the unchanged license with this documentation. Do not infer that it requires licensing unrelated sources or the entire resulting database under the same terms. It does require including the license and keeping redistributed Social Capital Atlas data or portions subject to it. It expressly covers combining the data with other sources where that could identify an individual. Do not accept the license for a numerical test without Luke's ruling. Q-021 did not authorize any handling of signed county-data links.

## County documentation and remaining checks

- **Geography and time.** Section 2.1 of the [July 2022 README](evidence/readme.pdf) defines the `county` identifier as a “5-digit county FIPS code.” It does not state the boundary vintage. The adult sample is U.S. Facebook users ages 25–44, active in the prior 30 days, with at least 100 U.S.-based Facebook friends and a nonmissing residential ZIP Code as of May 28, 2022. That reference date is not an annual series label. The July 2022 README and August 1, 2022 [package listing](https://data.humdata.org/api/3/action/package_show?id=85ee8e10-0c66-4635-b997-79b6fad44c71) describe one release, not a revision schedule. The README describes 2018 population as an ancillary field, not the date of the Facebook observations. The state, District of Columbia and territory roster remains unverified.
- **Measures and attribution.** Section 2.1 documents county economic connectedness, exposure and friending bias; clustering and support ratios; and volunteering and civic organizations. Childhood economic connectedness and childhood exposure use high school county rather than current residence. The civic organizations measure is the count of qualifying predicted Facebook Public Good pages per 1,000 users in the county. It assigns pages by listed address. These are Facebook-derived measures, not a census of all county residents.
- **Suppression.** Sections 1 and 3.3 state that economic connectedness, exposure and friending bias require at least 100 low-SES and at least 100 high-SES Facebook users per cell. Volunteering rates, clustering and support ratios require at least 100 Facebook users. Section 1 reports that seven counties were excluded under disclosure restrictions. Differential privacy noise is separate from cell exclusion. The county CSV's actual cell markers, county count, boundaries, actual size and tested values are not verified. The [package metadata](https://data.humdata.org/api/3/action/package_show?id=85ee8e10-0c66-4635-b997-79b6fad44c71) advertises 717,799 bytes for the CSV.

## Checks

- The [documentation probe](probe_documents.py) ran five HTTP requests. It reused the earlier verified Humanitarian Data Exchange robots reply. Its current version also checks that receipt's hash explicitly before future runs. No requests were repeated to verify the change.
- Poppler 24.02.0 parsed both PDFs with the [existing extraction program](../research_20261203T022819Z-35c5d659_dd1b5a43bce0/extract_document.cpp). The [license text](evidence/license.extract.txt) and [README text](evidence/readme.extract.txt) are extracts, not substitutes for the original PDFs.
- The [offline checker](check_documents.py) verified five receipt timestamps, two signed redirect sequences after the storage robots request, three retained original body sizes and SHA-256 hashes, PDF signatures and distinctive extracted text, and the 10 MB cap. The first expanded scan flagged the probe’s own two literal browser-challenge indicators. After excluding those two literals only in the probe source, the scan found no credential matches in the 13 files in this supplement directory. It confirmed that the requests covered only robots and the two documents.
- No county CSV schema, value, coverage, size, suppression marker or numerical download check ran. Do not mark the county route Ready on the strength of the documentation responses.
