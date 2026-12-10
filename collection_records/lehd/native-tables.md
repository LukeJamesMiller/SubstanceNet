# Census LEHD origin-destination block-pair tables

The [2017–2019 release manifest](../../snapshots/first-2025-12/row_56/manifest.json) identifies public originals. The `wide/` directory holds **only the parsed subset**. Each original has a separate directory. Read its `part-*.parquet` files in the order in `checks.json`. Every column is text. The record identifies the original compressed hash, the reconstructed CSV hash and the row count. The sidecar supplies the source URL, year, release and publisher checksum. Source: U.S. Census Bureau, LEHD Origin-Destination Employment Statistics.

## Variable dictionary

Definitions are from pages 5–6 of the [saved LODES Technical Document Version 8.5](../../access_test/row_56/research_20261203T022819Z-35c5d659_f745f545cc0e/evidence/lodes-tech.response). The [publisher document](https://lehd.ces.census.gov/doc/help/onthemap/LODESTechDoc.pdf) identifies 2020 census blocks and the 2025 TIGER/Line shapefiles for Version 8.5. Neither is the observation year.

| Native column | Source explanation | Unit |
|---|---|---|
| w_geocode | Workplace Census Block Code | 15-character code |
| h_geocode | Residence Census Block Code | 15-character code |
| S000 | Total number of jobs | Jobs |
| SA01 | Number of jobs of workers age 29 or younger | Jobs |
| SA02 | Number of jobs for workers age 30 to 54 | Jobs |
| SA03 | Number of jobs for workers age 55 or older | Jobs |
| SE01 | Number of jobs with earnings $1250/month or less | Jobs |
| SE02 | Number of jobs with earnings $1251/month to $3333/month | Jobs |
| SE03 | Number of jobs with earnings greater than $3333/month | Jobs |
| SI01 | Number of jobs in Goods Producing industry sectors | Jobs |
| SI02 | Number of jobs in Trade, Transportation, and Utilities industry sectors | Jobs |
| SI03 | Number of jobs in All Other Services industry sectors | Jobs |
| createdate | Date on which data was created, formatted as YYYYMMDD | Date |

## Interpretation and coverage

- Residence and workplace are distinct. These directed pairs are not county edges. `main` means both blocks are in the workplace state; `aux` means the residence is outside that state.
- The filename year identifies the observation year. `createdate` is not the observation date. Age groups in the study period cover ages 14–99. The source document's footnote 10 lists the industry sectors in each group.
- Keep JT00 (all jobs), JT01 (primary jobs), JT02 (all private jobs), JT03 (private primary jobs), JT04 (all federal jobs) and JT05 (federal primary jobs) separate. Their scopes overlap. Age, earnings and industry fields are separate breakdowns of jobs, not additive across breakdowns.
- The first two tables are Alabama auxiliary JT00 and JT01 for 2017. They contain 77,008 and 70,793 records. All ten job fields contain digits; zero missing cells and zero literal suppression markers were found. This does not establish that a block pair absent from the source had zero jobs.

## Reproduce and verify

Run `collectors/lehd_wide.py first-2025-12 2017 "$SUBSTANCENET_JOB_DIR/batch" --limit 24` using the pinned PyArrow environment in [RUNTIME_NOTES.md](../../RUNTIME_NOTES.md). The parser selects published but unparsed files in filename order. It reads verified local processing copies. An absent processing copy must be retrieved from its registered release asset before parsing. The program preserves each field and reconstructs the original decompressed CSV byte stream from the ordered Parquet parts. It requires the resulting SHA-256 to equal the Census checksum. For a finished private batch, run `python3 collectors/import_lehd_wide.py first-2025-12 BATCH_DIRECTORY`. No fresh Census download is needed for retained originals.
