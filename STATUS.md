# SubstanceNet project status

As of 2026-12-30, the repository is organized for native reader development and subsequent scientific dataset construction.

| Milestone | State | Evidence |
| --- | --- | --- |
| Collection and conversion | Historical, closed for this stage | [Saved conversion checkpoint](history/master-conversion/STATUS.md) |
| Private master transfer | Owner reported backup complete | [Final assembly and delivery contract](history/master-conversion/runtime/FORMAT_SUPPORT.md#final-assembly-and-private-google-drive-delivery) |
| Native Python reader | v0.1.0 released | [Reader](reader/), [wheel](releases/) |
| Reader regression tests | 44 offline tests passed | [Tests](reader/tests/) |
| Actual-drive acceptance | Pending | [Colab acceptance notebook](notebooks/Validate_SubstanceNet_Reader.ipynb) |
| Scientific harmonization and construction | Not implemented by native reader | [Specification](protocols/dataset_specification.md) |

The dated conversion checkpoint reported 34,976/34,976 source files processed. The final assembly contract required 102,136 credited catalog IDs, encompassing 102,108 canonical scan tables, eight FBI archive associations and 20 CMS occurrence aliases. These figures describe the preserved production records and contract, not a new independent verification of the owner's Drive copy.

**Next action:** run the acceptance notebook against the private master. Address concrete reader defects before implementing the scientific dataset constructor.

The archived conversion agent is not an active run. Historical requests, controls, budgets and status markers are retained as evidence, not current execution authorization.
