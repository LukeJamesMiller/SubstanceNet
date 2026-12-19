SubstanceNet  |  first-2025-12  |  Private Parquet master

Start with COMPLETE.json. It lists every other Drive file, size, SHA-256 and
MD5. A partial transfer has no completion receipt. master-finalization.json
describes the assembled local product. It does not confirm the upload.

Read one table
--------------
Keep read_master.py, source-documents.sqlite3 and members.csv together.
Use Python 3.10 or later. The reader only uses the standard library.
Choose a table_id from members.csv. For example, the 2024 California FBI
part can be inspected with this command.

  python read_master.py --table row-46-table-ded6022afe79c6c4a82e0c77

Download the manifest_archive and archive files listed for that table.
Keep them beside the reader. Extract into a new directory.

  python read_master.py --table row-46-table-ded6022afe79c6c4a82e0c77 --extract CA-2024

The output is TABLE.json and one or more original Parquet files in file_number
order. TABLE.json contains the native field descriptions, reader, source
metadata and original identity. The extraction checks each Parquet checksum.
The reader never follows absolute paths recorded on the original server.

Files and identities
--------------------
row-NN-part-XXXX.tar holds ordinary Parquet bytes grouped by source row.
Each TAR opens independently. manifests-XXXX.tar holds the original table
manifests. members.csv supplies all the portable paths. Open CSV identifiers
as text. One row in this CSV identifies one file in a table namespace.
Use alternate=0 for normal reads. Count table_rows once per canonical table.
An alternate record namespace links to the same payload. It adds no records.

source-documents.csv lists source documents. In source-documents.sqlite3,
join tables.source_document_id to documents.source_document_id and use the
JSON payload in each row. The alternate_namespaces table accepts historical
record namespaces. The metadata key fbi_archive_links maps FBI archive table
IDs to the retained part IDs. The archive and its parts cover the same records.

A record ID is snmr-v1:<record_namespace>:<native_ordinal>. For converted
tables use __substancenet_native_record_ordinal from the Parquet row. For
adopted native Parquet use first_native_ordinal plus the zero-based row
position across all files in file_number order, before filtering. Run
python read_master.py --record RECORD_ID with the corresponding manifest
TAR to look up a source document, member and native position. Replace
RECORD_ID with the actual identifier. Some source tables contain metadata.

source-map-extras.tar retains the original master-entrypoint.json, map JSONL
files, FBI and Alaska associations, and any included reference inventory or
native completion report. The SQLite and CSV companions are separate Drive
files. Original paths and file signatures describe the source machine.
Use members.csv for the portable locations. The data are source-native.
The master does not harmonize fields, impute values or duplicate the original
collection. Keep this private with the project's existing access restrictions.

CMS Part D prescriber addresses
------------------------------
cms-occurrences.csv maps 20 retained production copies from 2017 and 2018
to the 20 registered JSONL.GZ parts. Look up either table ID with --table.
The source document and record namespace belong to the part actually read.
Each copy uses the same native JSONL line numbers, including the header
offset. The SQLite metadata key cms_occurrence_links and the cms_occurrence
field of each affected locator carry the same links. The 2,367,833 records
are already in the canonical scan tables. Do not add them again.
