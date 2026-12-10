# FBI Crime Data Explorer: national Arrest Master File, 2018–2020

This private package is for SubstanceNet row 46 under Q-040. It is not published. It reused originals already staged by the job ending `8aa647b50c04`; no requests were sent to the FBI or any other host. The three original copies have the same names, bytes, and SHA-256 hashes as the staging receipts. The saved receipts retain retrieval times, original unsigned broker addresses, the source attribution, and the distinction between object-storage modification time and publication date. No exact release date was inferred.

## Failure and repair

The earlier offline validator bound historical editions to modern filenames. The historical ZIPs instead contain `ASR1MON`, `ASR6MON`, `ASR12MON`, and `ASRMONTHLY` national members. The 2018 paths are at the root; 2019 and 2020 have edition directories. The old inventory requirement therefore rejects the archives before parsing. The standard monthly width also does not account for a native `99` span at bytes 13–14 on some monthly header and offense rows. At those rows the reporting month starts at byte 15. The first examples are at monthly source lines 252,103 (2018), 247,544 (2019), and 218,690 (2020). Ordinary monthly agency headers retain their original width. An initial adaptation also failed to make parent directories for nested member names. That failed attempt's preflight receipt is retained separately; the corrected driver creates those private directories.

`programs/fbi_arrest_legacy_layout.py` binds the exact paths and layouts without altering the established newer-edition parser. Record type and header links allow the stored spans to reconstruct the original records in source order. The widened span is kept verbatim in `extended_monthly_geography_bytes`; it is not translated into a geographic identifier. `division` is inapplicable only for those extended records. For header matching on extended records the parser uses the common prefix through byte 12, not the ambiguous span. Other fields use the original documented layout with the observed one-byte shift. The Parquet tables retain ASCII text, all filler, and the complete monthly slot payloads, including zero tails.

Several summarized values and monthly dispositions end in `J` or `K`. Some slot payloads are not compatible with the documented nominal three-byte code and five-byte counter shape. Their original bytes were preserved. No marker was classified as documented suppression, and no non-decimal value was recoded or assigned a numeric or missing value. A focused 2018 slot-shape audit (`slot-shape-2018.json`) found that 244,986 of the nominally nonstandard records match a candidate three-byte code plus nine-byte counter syntax with a zero tail; 1,640 do not. Syntax compatibility is not publisher confirmation of a numeric interpretation. These arrays remain byte-exact and unprojected into counts. `structural-profile.jsonl` is the initial exploratory fixed-offset diagnosis; it intentionally does not correct the shifted records. Use `metadata/coverage.json` for final coverage and encoding counts.

## Coverage and checks

| Year | Original ZIP bytes | Native records | Monthly records | Widened monthly records | Nonstandard monthly slot payloads | Derived Parquet bytes |
|---|---:|---:|---:|---:|---:|---:|
| 2018 | 51,183,369 | 2,374,084 | 1,577,206 | 407 | 246,626 | 55,837,187 |
| 2019 | 47,221,745 | 2,308,755 | 1,520,197 | 697 | 20 | 51,810,038 |
| 2020 | 41,661,021 | 2,110,374 | 1,368,381 | 1,065 | 135 | 46,019,879 |

Every persisted Parquet row was read back and reconstructed. All 12 members matched their native bytes and SHA-256 hashes, including LF terminators. Reading the full members checked their ZIP CRCs. The driver verified state and agency identifiers as text, native county field shape, agency and monthly context, reporting-year labels, monthly labels, offense field shape, reporting flags, and field encodings. The original archive and registered layout hashes matched their receipts. The staged member credential checks were reused against the matching archive hashes. The generated candidate files passed credential checks during plan staging and importer verification. The four products overlap; their records must not be added together. All 12 months occur nationally in every edition; that does not mean every agency reported in every month. The geography remains reporting agency. The native county field is not FIPS, and there is no county attribution.

Each `validated-YYYY/integration-plan.json` maps 26 checked files, including 13 proposed row snapshot entries. There are 72 distinct destinations across the three maps. `importer-verify.log` records a successful read-only dry run that checked paths, current destination conflicts, shared program fingerprints, credentials, manifest additions, publisher-term hashes, member digests, and total rows. Each planned artifact is below the importer's Git file-size bound. `run-2018.log`, `run-2019.log`, and `run-2020.log` record the actual Parquet production runs.

## Reproduce or integrate

Use the existing PyArrow 20.0.0 environment. Run these commands from this private workspace. Set `BATCH` to the previous job's `batch` folder and `REPO` to the repository clone. Choose fresh output directories for reproduction, or use the completed outputs to revalidate their persisted fingerprints. No network operations run in these programs.

```sh
export PYTHONDONTWRITEBYTECODE=1
PY="$HOME/substancenet-parquet/bin/python"
for YEAR in 2018 2019 2020; do
  "$PY" programs/recover_legacy_asr.py --repository "$REPO" --batch "$BATCH" \
    --year "$YEAR" --output "reproduced-$YEAR"
  "$PY" programs/prepare_legacy_asr_integration.py --repository "$REPO" \
    --batch "$BATCH" --year "$YEAR" --validated "reproduced-$YEAR" \
    --acquisition collectors/fbi_broker_batch.py
done
python3 programs/profile_2018_asr_slots.py "$BATCH/originals/master_files/asr/asr-2018.zip"
```

The coordinator can apply `importer.patch` in the repository. The patch only adds the explicit legacy program destinations and a `--verify-only` exit before any write. Then use `collectors/import_fbi_arrest_batch.py WORKSPACE YEAR --verify-only` for inspection, or omit `--verify-only` to register approved results. The plans install the three legacy programs and preserve the exact year-specific evidence, sidecars, and manifest entries. Keep this report and `slot-shape-2018.json` with the collection record as explanatory evidence. This worker did not register, upload, publish, or update the shared checkout.

Source: Federal Bureau of Investigation, Uniform Crime Reporting Program, Crime Data Explorer. No FBI endorsement is implied.
