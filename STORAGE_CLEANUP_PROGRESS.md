# SubstanceNet storage cleanup

Updated UTC: 2026-12-14T03:43:23.951121+00:00

State: **running**. Step **4/5**.

Current operation: Reconciled the existing batched retirement ledger and Release preservation receipts; no new retirement in this checkpoint.

Remaining: 179,248 inventoried (241,634,966,068 logical bytes); 114,697 recorded verified, including 14 newly saved (20,964,431,287 bytes); 114,547 retired (109,910,541,933 logical bytes; 107,001,946,112 allocated bytes at final unlink); 150 required retained. 64,551 remain (131,718,467,458 bytes).

Issue: 58 private quarantine files (15,164,580 bytes) held without a verified approved private destination. Independent work remains: 64,493 pending, dominated by completed census SQLite catalogs and associated WAL files; no public upload of those files has been authorized by this checkpoint.

Inventoried: 179248 files; 241634966068 bytes  
Remote verified: 114697 files; 109916498610 bytes  
Newly saved: 14 files; 20964431287 bytes  
Deleted: 114547 files; 109910541933 bytes  
Remaining: 64551 files; 131718467458 bytes  
Blocked: 58 files; 15164580 bytes

[Storage audit](storage/cleanup/44f47fb56c17eb047092/)

The completed census is retained. Storage actions are recorded separately.
