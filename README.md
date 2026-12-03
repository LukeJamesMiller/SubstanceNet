# SubstanceNet

SubstanceNet is a county-level dataset under development for substance-use research in the United States. [Section 3 of the specification](protocols/dataset_specification.md#3-fixed-source-list) fixes 52 sources for the first collection. The [access summary](access_test/SUMMARY.md) covers all 61 candidates.

Collection is in progress. `python3 collectors/census_gazetteer.py first-2025-12 2025-12` fetches the national Census Gazetteer county archives for 2016–2025 into a new snapshot directory. An existing source directory is never overwritten. The collector uses the Python standard library. See [project status](STATUS.md) for the snapshot checks and outstanding work. No dataset class or default parameters have been published.
