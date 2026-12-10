# CDC WONDER annual county mortality tables

The [72 wide Parquet tables and reconstruction receipts](../../snapshots/first-2025-12/row_09/annual-tables/) retain all native columns from the D176 annual exports for 2018–2025. The filename identifies the query. In the combined export, parent code `D` is the drug outcome restricted by the query to D1–D4. Parent code `A` is the alcohol outcome. The drug-specific queries overlap. Do not sum them. The suicide query has no drug or alcohol restriction.

## Measure dictionary

| Native column | Unit and interpretation |
|---|---|
| Deaths | Released death count for the selected outcome. |
| Population | Persons in the source denominator. The same population can accompany more than one outcome. |
| Crude Rate | Deaths per 100,000 population. |
| Crude Rate Lower 95% Confidence Interval | Lower bound, in deaths per 100,000 population. |
| Crude Rate Upper 95% Confidence Interval | Upper bound, in deaths per 100,000 population. |
| Crude Rate Standard Error | Standard error of the crude rate, in deaths per 100,000 population. |

Each native column is text. Each measure has a separate flag column. `Suppressed` maps only to `suppressed_by_source`; `Not Available` maps to `unavailable_in_source`. These markers remain in their cells. Numeric cells use `observed` through 2024 and `provisional` for 2025. The release status also applies to the whole table. The 94,447 zero death cells are explicit source values, not replacements. County codes retain leading zeros. County geography vintage is not assumed to equal observation year. The receipts list codes absent from the Census list for the observation year; no code was replaced.

Use each table with its same-stem original TSV and sidecar in the parent directory. The original footer gives the CDC citation, release-specific caveats, geographic notes and query settings. Q-005 and Q-039 apply; do not infer suppressed counts. Each Parquet schema includes the source filename, SHA-256, release and status. To rebuild, run `~/substancenet-parquet/bin/python collectors/parse_wonder_annual.py first-2025-12` with PyArrow 20.0.0. The check compares all parsed source columns in order, not just the death counts.
