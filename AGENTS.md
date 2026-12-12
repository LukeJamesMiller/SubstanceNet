# SubstanceNet agent directions

The current task is the census of the closed `first-2025-12` collection.

1. Read [current owner instructions](OVERRIDES.md), [standing rules](protocols/standing_rules.md), [status](STATUS.md), and [census instructions](CENSUS.md).
2. Use [collection closeout](collection_records/execution/collection-closeout.json) for source dispositions and [specification section 3](protocols/dataset_specification.md#3-fixed-source-list) for the selected source list. Consult source records and archived rulings when their specific conditions matter.
3. Run the installed census entry point. Reuse valid receipts. Keep ordinary work deterministic and use bounded repair assistance for actual reader failures.
4. Maintain terminal and GitHub reports of current work, issues, and progress against the whole. Never infer successful publication from a local commit.
5. Treat `docs/history/` and superseded update packages as history. Do not restart completed collection tasks or install an old runtime because an archived instruction names it.

Methods and routine fixes are delegated. New scientific choices and changes to owner rulings require an explicit owner instruction. Preserve data, local work, history, and the spending ledger. Do not put credentials in files or reports.
