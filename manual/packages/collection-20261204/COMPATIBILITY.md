# Existing supervisor entry points

Repository organization does not require freezing snapshot, manual, data, manifest, collector, or general script paths. Update references wherever those files move.

The installed supervisor currently expects:

- Root owner control: OVERRIDES.md. Only owner changes fetched from GitHub are accepted.
- Root state: STATUS.md and QUESTIONS.md. Preserve the managed status block and discoverable open questions and compact approval records, including Q-034.
- Protocol paths: protocols/standing_rules.md, protocols/candidate_sources.md, protocols/dataset_specification.md. The first two are immutable in agent-produced commits.
- Inventory: access_test/progress.json. Indexed records can move within access_test/ if their record paths are updated.
- Active output: results/. Older reports can be organized while active reports and metrics retain their expected location.
- Completion report: exploration/REPORT.md.
- Root optional context: PARAMETERS.md and RUNTIME_NOTES.md. These are automatically read only at those paths.

The live supervisor and spending ledger are outside the repository, in the existing home-directory runtime locations. Repository reorganization does not require moving them.
