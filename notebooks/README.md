# Notebooks

| Notebook | Purpose |
| --- | --- |
| [Validate_SubstanceNet_Reader.ipynb](Validate_SubstanceNet_Reader.ipynb) | Actual-master reader acceptance with bounded Parquet reads, provenance checks and a local JSON report |

[Open the acceptance notebook in Colab](https://colab.research.google.com/github/LukeJamesMiller/SubstanceNet/blob/main/notebooks/Validate_SubstanceNet_Reader.ipynb).

The notebook checks the versioned wheel digest, installs the reader and accesses the [public master folder](https://drive.google.com/drive/folders/11gdn4YkowKsgS-al0WyPjhE-J1w_z2Nn) directly. It does not mount a personal Drive or download the full master. The catalog, member index and receipt are cached locally (approximately 592 MB of source metadata); selected TAR byte ranges are read remotely. If anonymous range requests are unsupported, provide an optional Drive API key using the `GOOGLE_DRIVE_API_KEY` Colab secret or environment variable. An existing local master can be selected through `MASTER_ROOT_OVERRIDE`.

[Actual public-master acceptance report (2026-12-30)](reports/public-master-2026-12-30.json): PASS using the exact v0.2.0 wheel and notebook code in an isolated Python process.

Multipart reading is checked when the selected master contains multipart canonical tables; the current snapshot has none. Offline fixtures cover multipart access. Do not commit API keys or notebook outputs.
