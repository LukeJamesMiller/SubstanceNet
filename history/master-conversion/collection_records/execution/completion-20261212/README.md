# Finite collection completion

Preparation record (UTC): 2026-12-12T16:13:51Z

The earlier 42-task execution is complete. The selected collection remains open for rows **26, 27, 29, 37 and 43**. The [execution-12 update](https://github.com/LukeJamesMiller/SubstanceNet/commit/c5fee3ae177ecc4820686dfda9bde87c43a73353) is published; production acquisition had not started when this record was prepared. See [STATUS.md](../../../STATUS.md) for the current run.

[Download, installation and launch instructions](https://github.com/LukeJamesMiller/SubstanceNet/blob/execution-update-20261210/runtime_updates/execution_20261210/README.md).

## Executable queue

| Row | Source | Action |
|---:|---|---|
| 26 | CMS NPPES provider registry | The previous blanket exclusion is superseded. Execute the finite CMS/NBER historical monthly-original pass; register obtainable study-period originals and preserve actual access or suitability evidence for every excluded month. |
| 27 | HRSA shortage area designations | All 11 recovered originals (nine PDFs and two workbooks) remain to be registered as undated evidence. Retain the verified October 15, 2024 observations; archive capture dates do not establish new observation dates. |
| 29 | CMS Provider of Services file | Recover QIES Q1 2025 through official CMS API edition 315bbdac-3888-43d9-9012-a9a2e29ca179 (116,047 records in current metadata). This route resolves the conflicting CLIA catalog filename. Existing POS originals remain registered. |
| 37 | Census Small Area Income and Poverty Estimates | Add the 2025 national SAIPE income and poverty text file and its layout. Census released this study-period edition on December 10, 2026; the existing snapshot covers 2015–2024. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Collect the accessible 2015–2019, 2017–2021, 2018–2022 and 2019–2023 native CHAS county ZIPs. Preserve existing editions, pooled periods, margins and native identifiers. |
| 56 | LEHD origin-destination files | The snapshot already registers 4,764 original archives and 48 annual job-type county-flow tables covering 2017–2024. The former 2017–2020 label was stale. Alaska is absent throughout 2017–2024 and Michigan in 2022–2024; retain these source limitations. |

## Disposition rules

- Keep collected originals, native geography, source dates, margins and suppression markers.
- Collect known suitable accessible products. Reuse completed registrations.
- Exclude unavailable or unsuitable portions only with a specific reason and durable source evidence.
- A local, parser, credential, storage or publication error remains an execution problem.
- Temporary failures of current LEHD metadata checks cannot undo the complete saved 2017–2024 inventory.
- Retain documented source limitations, including later FCC Form 477 periods without an established accessible original, unavailable CBP 2024 and later SVI editions, and the unreleased ACS 2021–2025 edition scheduled for January 2027.

## Reporting

The shell reports activity and a 30-second heartbeat. GitHub receives five-minute checkpoints and immediate completed-batch publication. [dispositions.json](dispositions.json) records exact decisions. [../collection-closeout.json](../collection-closeout.json) remains false until all selected rows are supported terminal decisions. An interrupted run resumes from preserved receipts and registrations.

Primary publisher URLs and observed metadata are recorded in [COLLECTION_GAP_FINDINGS.json](COLLECTION_GAP_FINDINGS.json). These review findings do not claim production downloads.

No model calls, broad test suite or re-download audit is required by this completion pass. The census is not launched automatically.
