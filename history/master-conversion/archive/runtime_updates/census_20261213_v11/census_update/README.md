# SubstanceNet census v11

Version: `2026-12-census-11`.

This update fixes the observed v10 ACS retry cycle. It retains the five inspected ACS reader improvements produced by the running agent through 2026-12-13 14:56 UTC and corrects the supervisor and catalog paths that prevented those improvements from finishing efficiently.

- Allocate source RAM using actual remaining concurrency, then admit growth from genuinely unreserved memory while preserving a finite process guard.
- Preserve learned source memory needs across reader revisions.
- Bind a checked repair to its actual reader revision and invocation; superseded cancellations and intermediate memory retries do not close it.
- Reuse retained ACS templates and shared schema/type inspections.
- Describe retained ACS templates, geography, summary-file and sequence archives, plus text descriptors, from their recorded collection metadata and provenance.
- Validate unchanged candidate-location evidence once per shared query/node; preserve immutable catalog references through saves.
- Publish acquired-object accounting and confirmed locations without duplicating large ambiguous search-result lists in every public artifact.
- Render disk-backed metadata values correctly and distinguish metadata remaining from sources awaiting final analysis.

Use [CENSUS.md](CENSUS.md) for the stop/install/resume command and parameter table. Existing spending controls, credentials and completed source profiles remain available. [VERIFICATION.md](VERIFICATION.md) records the focused checks and scale fixture.

The single-file installer is `substancenet_census_update_v11.py` at the repository root. Installing it updates the runtime; publishing this directory alone does not change the running Droplet.
