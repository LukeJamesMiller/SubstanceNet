# Census county population estimates: first snapshot reconciliation

The [offline inventory](reconciliation.json) links the 330 registered originals to 596 derived files by checking their sidecars, the source manifest and the expected table paths. For the partitioned joint demographic series it also checks all expected partition starts against the recorded row counts. All addresses in the saved grouped-age, single-age and municipio/intercensal inventories are registered. This checks inventory coverage, not cell values. The previous [source-to-table checks](../../docs/history/status-20261204.md) still apply.

**April 1, 2020:** The [registered national file](../../snapshots/first-2025-12/row_02/co-est2020.csv.sidecar.json) contains the Census Bureau’s estimate based on the 2010 Census. It is neither a 2020 Census count nor a July estimate. The [validation](../../snapshots/first-2025-12/row_02/co-est2020-checks.json) reconstructed all 3,194 native records. Two Alaska county equivalents carry `X` for the 2010 Census count; those markers are not suppressed counts.

Run `python3 collectors/reconcile_population_inventory.py` from the checkout to regenerate the inventory. It makes no network requests. The three saved URL lists are not an exhaustive publisher catalog.
