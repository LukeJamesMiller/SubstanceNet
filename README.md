# SubstanceNet

SubstanceNet is a county-level dataset under development for substance-use research in the United States. [Section 3 of the specification](protocols/dataset_specification.md#3-fixed-source-list) fixes 52 sources for the first collection. The [access summary](access_test/SUMMARY.md) covers all 61 candidates.

Collection is in progress. `python3 collectors/census_gazetteer.py first-2025-12 2025-12` fetches the national Census Gazetteer county archives for 2016–2025 into a new snapshot directory. An existing source directory is never overwritten. The collector uses the Python standard library. See [project status](STATUS.md) for the snapshot checks and outstanding work. No dataset class or default parameters have been published.

Run `python3 collectors/derive_gazetteer.py LABEL` after collecting the Gazetteer archives. It writes and verifies the long table, variable dictionary, input hashes and issue list. Run `python3 collectors/snapshot_manifest.py LABEL` to verify source inventories and index the snapshot.

`python3 collectors/census_county_geography.py LABEL 2025-12` collects the national reference files and Connecticut crosswalk. `python3 collectors/derive_decennial_codes.py LABEL` builds and checks the decennial county lists. `python3 collectors/derive_geography_changes.py LABEL` builds and verifies the change notes and both Connecticut crosswalks. `python3 collectors/derive_annual_geographies.py LABEL` reshapes all six native geography levels in the annual workbooks and checks every reconstructed row. With both sources present, `python3 collectors/check_gazetteer_codes.py LABEL` lists Gazetteer county codes absent from the corresponding annual Census reference workbook.

`python3 collectors/census_adjacency.py LABEL 2025-12` collects the four national Census county adjacency editions. With the row 1 county references present, `python3 collectors/derive_adjacency.py LABEL` reconstructs and checks the directed relationship tables and lists unmatched county codes. It does not construct a graph.

`python3 collectors/nchs_classifications.py LABEL 2025-12` collects and reconstructs the two authorized NCHS county classification editions. It preserves native identifiers, literal periods and blanks. With row 1 available it also compares the 2023 edition with the 2023 Census roster.

`python3 collectors/usda_continuum_codes.py LABEL 2025-12` collects the 2013 and 2023 USDA rural-urban continuum workbooks. It uses Python 3.12.3 and Ubuntu `libfreexl1` 2.0.0-1build2. The two classifications remain separate. The derived tables do not assign a period of validity to either edition.

`python3 collectors/building_permits.py LABEL 2025-12` collects the inventoried annual county and Island Areas text files from the Census Building Permits Survey. `python3 collectors/derive_building_permits.py LABEL` verifies the long table and compares identifiers with the row 1 observation-year rosters. It retains reported-only figures separately from estimates with imputation.

`python3 collectors/omb_delineations.py LABEL 2025-12` collects the six Census county workbooks and six OMB bulletins. `python3 collectors/derive_delineations.py LABEL` verifies the twelve native membership fields per county and compares the codes with the row 1 release-year rosters. It uses the same FreeXL library as the USDA workbook reader. Workbook publication dates and OMB delineation dates are distinct.

`python3 collectors/fhfa_house_prices.py LABEL 2025-12` collects and reconstructs the FHFA annual county house price workbook. The developmental indexes are not seasonally adjusted. A workbook covering historical years does not replace the corresponding historical releases.

`python3 collectors/dea_nflis.py LABEL 2025-12` collects the 16 signed-out DEA NFLIS-Drug public archives. Distribute them without charge under Q-013. Retain the table citations and `NOTICE.txt`. `python3 collectors/derive_nflis_state_counts.py LABEL` reconstructs the state counts in the 15 Table 2 CSVs. `python3 collectors/derive_nflis_additional_csv.py LABEL` reconstructs all 59 CSVs for Tables 1 and 3–5, preserving the national estimates separately from the state counts. `python3 collectors/derive_nflis_workbooks.py LABEL` reconstructs the five 2022 publication tables and preserves four auxiliary sheets separately. Install `collectors/requirements-nflis-pdf.txt` in a Python environment. `python3 collectors/derive_nflis_pdf.py LABEL` reads the PDF-only 2016 Table 5. It verifies all state counts using both plain and positional text extraction.

`python3 collectors/census_snap.py LABEL 2025-12` collects the Census SNAP recipient CSV and binary workbook. `python3 collectors/derive_census_snap.py LABEL` reconstructs and compares both tables. Binary workbook parsing uses Ubuntu libfreexl1 2.0.0-1build2. The source formats differ in their representation of 35 cells.

`python3 collectors/jec_social_capital.py LABEL 2025-12` collects the Joint Economic Committee social capital index workbook. The collector reconstructs its four state tables and four county tables, including indicators not used in the index. The sidecar gives the publisher’s requested citation. The April 2018 publication date is not a common measurement period.

`python3 collectors/acs_commuting.py LABEL 2025-12` collects the eight county-to-county workbooks in the four verified ACS commuting editions. `python3 collectors/profile_commuting.py LABEL` inventories worksheet cell counts. A profile is not a derived flow table. Publication dates differ from the five-year observation windows.
