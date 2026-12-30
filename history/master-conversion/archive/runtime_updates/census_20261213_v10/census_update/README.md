# SubstanceNet census v10

This update uses retained collection metadata and completed catalogs to establish sizes, types, temporality, relationships, source contributions and storage scenarios. It shares schemas across partitions and inspects payloads for specific missing evidence. A provisional census is published during work.

Read `CENSUS.md` for installation, launch commands, outputs and limits. `LIVE_CONTROLS.md` describes live direction. `VERIFICATION.md` records the checks actually performed for this package.

The installer preserves the current runtime interface, credentials, ledger, data and checkpoints. It backs up replaced files and waits for the supervisor lock. The Droplet must install this version before its behavior changes.
