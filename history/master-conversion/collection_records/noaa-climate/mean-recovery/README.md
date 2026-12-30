# NOAA county mean-temperature recovery

The first snapshot lacked NOAA county mean temperature after the November filename `climdiv-tmpccy-v1.0.0-20261105` returned HTTP 503. The current NOAA index and county-layout requests also previously returned HTTP 503. No failed November download was repeated.

The saved NOAA release schedule advertised a December 8 release. On December 9, 2026, a revalidation GET of the permitted current index returned HTTP 200. The index listed a new dated filename, `climdiv-tmpccy-v1.0.0-20261207`. A full GET of that exact link returned HTTP 200 and 40,923,036 original bytes. The request receipts record the complete UTC timings and the explicitly selected headers. The listing is saved as evidence, not as a county data payload. The saved NOAA policy, metadata and robots response hashes were verified before both new requests. No fresh terms retrieval was made. The disallowed archive was not requested.

The whole original has SHA-256 `69183a4493a51af39f9b977c21ac4fa550ecba38c9f8ac3d0ec37c2eab8958ca`. The release label is `v1.0.0-20261207`. The existing precipitation, maximum and minimum temperature originals retain their November release labels. No substitute data were calculated, no cross-version comparison ran, and no other NOAA payload was downloaded or rederived.

The mean-temperature file has 413,364 unique county-year keys and 4,960,368 monthly fields. It contains the same 3,142 native NOAA codes in each of the nine study years and 339,336 study-period county-months. No missing, unexplained or suppression marker occurs in the study period. Across the whole file, there are 4,957,226 modeled estimates and 3,142 literal `-99.90` fields in December 2026. The latter are retained with the existing unexplained marker flag and are not numeric temperatures. No documented `-99.99` missing marker or explicit suppression marker was found. Nonmarker periods run from January 1895 through November 2026. The raw file contains fields through December 2026.

The derived table keeps the five-character NOAA codes, monthly start and end dates, element `02`, padded original cells, the original release label, and the documented Fahrenheit unit. NOAA codes are not directly comparable to Census GEOIDs. The geographic boundary vintage is unstated. The profile lists the 38 native identifiers not in the publisher crosswalk and the three crosswalk IDs absent from the original. No recoding or geographic attribution was applied.

The long table reconstructs the exact original SHA-256, including fixed-width padding and newlines. The merged snapshot manifest has 19 entries plus the manifest itself. The staged sizes and hashes, original sidecar, variable dictionary, monthly scope, parsed flags and credential screens passed. Unchanged snapshot entries were not rehashed; their recorded digests and metadata entries were carried forward.

No credentials, manual action, splitting, or additional approval were required. This is a private worker result and is not yet published. The overlay contains seven files for `snapshots/first-2025-12/row_61/`. The base checkout is `5f7866d71519dfac90f69eb2e6d9e95c4bcdc858`. Preserve the sidecar's distinction between the base checkout and the exact executed fetch-script digest. Review the file set against the current coordinator checkout before integration, and preserve any concurrent row 61 updates.

## Reproduce from saved bytes

After integrating the collector files, run the following from the repository root. Set `PRIVATE_JOB` to this worker workspace or another private directory containing the original and receipt. The output directory must not yet exist. This command makes no network requests.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 collectors/stage_noaa_mean_recovery.py \
  snapshots/first-2025-12/row_61 "$PRIVATE_JOB/verify-row-61" \
  "$PRIVATE_JOB/row_61/climdiv-tmpccy-v1.0.0-20261207" \
  "$PRIVATE_JOB/network/climdiv-tmpccy-v1.0.0-20261207.json" \
  collectors/fetch_noaa_mean_recovery.py
```

Use the pre-integration snapshot as the base. The staging command rejects an already-registered original. For a standalone reconstruction after integration, use `reconstruct` from `collectors/derive_noaa_climate.py` with product `tmpccy`, release bytes `b'v1.0.0-20261207'` and the SHA-256 above.
