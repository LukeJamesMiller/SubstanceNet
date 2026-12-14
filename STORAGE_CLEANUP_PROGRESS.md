# SubstanceNet storage cleanup

Updated UTC: 2026-12-14T03:35:22.829868+00:00

State: **running**. Step **2/5**.

Current operation: Checked remaining cross-filename Git candidates against confirmed remote main; no additional matches. Grouped pending workspace material using the existing ledger without reading payloads.

Remaining: 179,248 files inventoried (241,634,966,068 logical bytes); 114,697 verified offsite, including 14 newly saved (20,964,431,287 bytes); 114,547 retired (109,910,541,933 logical bytes; 107,001,946,112 allocated bytes at final unlink); 150 required files retained. 64,551 files (131,718,467,458 bytes) remain outside required retention.

Issue: Q-053 covers 58 quarantined originals (15,164,580 bytes). The other 64,493 files are pending, not owner-blocked. Census SQLite databases and WALs alone account for 409 pending files and 122,389,711,912 bytes; they are not cleared for public upload or deletion.

Inventoried: 179248 files; 241634966068 bytes  
Remote verified: 114697 files; 109916498610 bytes  
Newly saved: 14 files; 20964431287 bytes  
Deleted: 114547 files; 109910541933 bytes  
Remaining: 64551 files; 131718467458 bytes  
Blocked: 58 files; 15164580 bytes

[Storage audit](storage/cleanup/44f47fb56c17eb047092/)

The completed census is retained. Storage actions are recorded separately.
