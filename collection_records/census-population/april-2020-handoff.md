# Incremental handoff: Census Vintage 2020 April 1 estimate

## Acquisition and validation

The approved Census bulk route under Q-001 returned HTTP 200 to one unauthenticated whole-file GET. The [download receipt](../../snapshots/first-2025-12/row_02/co-est2020.csv.download.json) records the public address, UTC retrieval time, 396,305 bytes, and SHA-256 `480b0e957ec35b07c0335189559da3f11dc1f26990642eb4b50126c31e42f4fa`. The file is staged byte for byte. No API, credential, agreement acceptance, or manual step was used. The saved bulk policy and file-host robots evidence was verified against its receipts from the read-only repository. The robots policy permits this address. This was not a fresh terms review. The already-reviewed bulk finding is attribution-required.

> The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.
>
> Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.

Source: U.S. Census Bureau, Population Division.

The publisher's `co-est2020.pdf` identifies the May 2021 release and July 2021 update. `POPESTIMATE042020` is the resident population estimate on April 1, 2020, based on the 2010 Census. It is not a 2020 Census count or a July estimate. `POPESTIMATE2020` is dated July 1, 2020. This job did not compare releases or equivalent tables.

The [recorded checks](../../snapshots/first-2025-12/row_02/co-est2020-checks.json) cover all 21 native fields and 3,194 records. The table preserves 44,716 population cells and reconstructs every parsed native row in order. All 14 measures have the publisher's dates and persons as units. There are 51 state-level records and 3,143 county-level records. Every county code is text and appears in the Vintage 2020 Census county list. The file covers the 50 states and District of Columbia, not the 78 Puerto Rico municipios in the reference roster. The two `X` markers at `02063` and `02066` occur only in `CENSUS2010POP`. They remain `X` with the `area_not_yet_formed` flag. The source and derived suppression counts are both zero. No file splitting was needed. The new payloads passed the repository's scoped environment credential and Mapbox pattern checks. The compressed table was also scanned after decompression. No collection-wide validation was run. The `pdftotext` binary was unavailable; the installed pypdf environment successfully read the saved layout instead.

## Registration

All seven payloads are registered in the source and snapshot manifests. The original and its parsed table remain separate. The collector supports private acquisition and offline derivation; see the [source inventory](README.md) for the current reconciliation. No further transfer from the private workspace is needed for this edition.

The supervisor assigned base `be8caef80f9b5574e597c8c313394b575a161a58`. At packaging the read-only checkout was `14cb11b6f961e135766d0ef33eaa1a3b8a4fb49a`. The relevant Census evidence, helper programs and snapshot source paths did not differ between those commits. The script used for the fetch-only invocation is retained in private `execution_evidence/census_population_april_2020-fetch-executed.py` with SHA-256 `e231fdbc0a1246730fae02c246ce225e387fa250052c248c95b4b2cda9364284`. The collector SHA-256 in the sidecar identifies the later packaging script. Neither worker script was committed during the job.
