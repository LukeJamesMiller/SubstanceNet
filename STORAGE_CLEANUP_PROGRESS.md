# SubstanceNet storage cleanup

Updated UTC: 2026-12-14T03:21:10.991330+00:00

State: **running**. Step **4/5**.

Current operation: Reconciled the local deletion ledger and published Q-053 for the private quarantine originals. Existing preservation and retirement checkpoints remain intact.

Remaining: 179,248 inventoried (241,634,966,068 logical bytes); 114,697 verified offsite (109,916,498,610 bytes), including 14 newly saved (20,964,431,287 bytes); 114,547 retired (109,910,541,933 logical bytes; 107,001,946,112 allocated bytes at final unlink). 150 required files retained, and 64,551 files (131,718,467,458 bytes) remain outside that category.

Issue: Q-053 holds 58 files (15,164,580 bytes). The other 64,493 files are pending, not owner-blocked. Observed free space increased by 57,322,745,856 bytes on the production volume and 48,671,137,792 bytes on the checkout filesystem.

Inventoried: 179248 files; 241634966068 bytes  
Remote verified: 114697 files; 109916498610 bytes  
Newly saved: 14 files; 20964431287 bytes  
Deleted: 114547 files; 109910541933 bytes  
Remaining: 64551 files; 131718467458 bytes  
Blocked: 58 files; 15164580 bytes

[Storage audit](storage/cleanup/44f47fb56c17eb047092/)

The completed census is retained. Storage actions are recorded separately.
