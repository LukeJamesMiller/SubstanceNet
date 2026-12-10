# Row 47: 2012–2016 national non-tract archive

## Review basis

The saved [2016 Census directory](https://www2.census.gov/programs-surveys/acs/summary_file/2016/data/5_year_entire_sf/) lists the national all-geographies-except-tracts-and-block-groups and tract/block-group archives separately. The saved directory receipt records retrieval on 2026-12-04 and SHA-256 `55e8ecc0e3adf97229b3f1eab74c66291e9020a3bd6e9b3c59846af03bc674a8`.

The local [2015 Census Summary File Technical Documentation](https://www2.census.gov/programs-surveys/acs/summary_file/2015/documentation/tech_docs/2015_SummaryFile_Tech_Doc.pdf), section 2.5, documents the sequence naming convention (`e` or `m`, year, period, geography, sequence, and `000.txt`) and comma-delimited layout. This adjacent-edition documentation is corroborating format guidance, not documentation of `chip9.acs`. The 2016 roster and the extra member are established by the staged 2016 archive itself, not extrapolated from the 2015 archive.

The old checker rejected `data/tab4/sumfile/prod/2012thru2016/group1/chip9.acs` because it expected every regular member to have a canonical estimate or margin-of-error filename. An initial read found a regular member at tar entry 9,300 with 46,543 bytes. Its first six records carry the header fields `ACSSF,2016m5,wy,000,0001`. That creates a consequential ambiguity: is it an additional tabulation or a second copy of the already expected Wyoming sequence `0001` margin-of-error member? The corrected single-pass scan hashes only those two member payloads to check byte identity. Neither member is extracted, removed, renamed, or counted twice in the canonical roster.

## Staging and publication

The [staged record](../first-2025-12/2016/All_Geographies_Not_Tracts_Block_Groups.tar.gz.json) records the source address, transfer segments, original hash, ordered part hashes, planned asset URLs and sample checks. The full original and the four verified parts are separate processing copies, not yet public. No national derived table is registered. The [structural log](structural-check.log) is from the original full scan. The [registration log](registration-check.log) records the later byte comparison and concatenated hash check.

To resume the draft transfer, run one private production command with exclusive GitHub release-mutation and upload-host reservations. From the fresh workspace run:

```sh
export PYTHONDONTWRITEBYTECODE=1
/usr/bin/python3 "$SUBSTANCENET_REPO/collectors/stage_acs_2016_release.py" /mnt/substancenet_data/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-04a30efd582f/staging/first-2025-12/acs-summary-file/2016
```

Keep the earlier original in job `20261209T232920Z-5be5a609-73414120930f`. The uploader verifies the content of each missing asset before transfer. The two small ZIP originals are under the mounted release-staging directory. The coordinator must review the draft receipt, publish the verified roster, confirm public addresses and digests and register the sidecars. Use `collectors/reassemble_release_asset.py` with the staged record and a directory containing the four named parts to verify their concatenation. The optional `--destination` argument restores the original byte stream to a new file.
