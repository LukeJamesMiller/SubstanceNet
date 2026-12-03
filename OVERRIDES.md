# User Overrides

## Supervisor Settings

| Setting | Value |
|---|---|
| Acknowledged credential incidents | da57bab |

## Instructions

Ordinary attribution, source-citation and non-endorsement conditions
are approved for SubstanceNet's data sources. Apply them in source
documentation and outputs. Do not open or reopen an owner-permission
question solely because these conditions apply.

Apply the specific authorizations in Q-005 through Q-009. Failed
documentation requests do not revoke those approvals. Record
unavailable pages as documentation gaps and failed data requests
as technical access failures.

Write source-access errors, failed tests and unresolved technical
limitations to STATUS.md as well as the detailed access record.
Include the affected source, attempted action, response or error,
current authorization, and next technical step. Continue other
unblocked work.

Continue despite the HUD User API token exposure recorded in commit da57bab.

This known incident must not block merging, committing, publishing,
or further work. Do not require token replacement before continuing.

Use the HUD token supplied through the environment. Do not write its
value into new files, reports, or commits.

Record in STATUS.md that the prior run stopped on this incident and
that this override authorizes continuation. State that the CDC WONDER
access test was unfinished when that run stopped.

Preserve existing work and Git history. Resume the unfinished
CDC WONDER access test, then continue with other unblocked work.



### Approved source access and publication

The owner has approved the source uses covered by Q-005 through Q-008: CDC WONDER county mortality exports, the HUD-USPS ZIP Code Crosswalk API, the 2023–2025 HUD Continuum of Care boundary archives, and the 2013 and 2023 NCHS Urban-Rural county classifications. Apply the specific rulings in QUESTIONS.md.

For these sources, unavailable terms or documentation pages are documentation gaps. Failed documentation requests, including empty HTTP 202 responses or HTTP 403/404 responses, must not by themselves trigger another request for permission or manual browser copies. Record the failed address, retrieval time and response accurately. Use the owner's ruling as the approval authority; do not claim unread pages were reviewed.

Proceed with the approved access tests using existing credentials and available official routes. Carry forward the approvals into collection and publication when those phases begin. Retain the existing test-size limits and phase gates. Do not reopen these approvals on the same evidence or on hypothetical file-specific restrictions. A new question requires materially new evidence of an uncovered restriction or a genuinely necessary new action by the owner.

Update STATUS.md and the access records with actual outcomes. Distinguish documentation gaps from technical inability to retrieve data. Continue other unblocked work when a technical access problem remains.

<!-- substancenet-throughput-override:start -->
### Throughput and bounded source work

This owner-authorized operational override governs work order and execution.
It takes precedence over earlier instructions that require serial source
investigation, repeat permission requests for the routine terms authorized
below, or stopping all work because one source has a technical failure.
Existing credential-incident acknowledgments, source decisions, and scientific
and construction choices remain in effect.

Use Astra with medium reasoning as the coordinator. It selects work, reviews
the evidence, integrates the results, and publishes. It may run up to three
tool-enabled Sol workers concurrently, with medium reasoning, each assigned a
different source and an isolated Git worktree. Workers must not publish, change
OVERRIDES.md, alter the protocol files, or make owner decisions.

Investigate untouched sources on the existing candidate list before repeatedly
revisiting technically deferred sources. Use a bounded first pass of at most
15 minutes and 24 worker API requests per source. Reuse already-read project
context and agency-wide terms where their applicability to that source is
established. Record the supporting URL and scope; do not assume one agency's
terms cover another agency or an excluded product. Avoid repeating broad
searches or rereading unchanged common context for every source.

Routine attribution, citation, and nonendorsement requirements for the listed
public agency sources are authorized. Comply with them and record the terms;
do not ask for permission again solely because those requirements apply.
This authorization does not decide other substantive license restrictions,
costs, restricted access, or questions reserved for the owner.

For a purely technical obstacle, try available alternatives within the source
limit, preserve the observed error and partial evidence, and mark the source
Deferred with a next technical step. Examples include an unavailable endpoint,
HTTP errors, throttling, an authentication configuration problem, a parser
failure, or exhausting the source time or call limit. A Deferred source does
not require a new question for the owner. Continue with the other sources.
Use Needs Luke and an open question when an actual owner decision is required.
Do not describe an unsuccessful test as successful or mark an incomplete
access investigation complete.

These are concurrent access-investigation batches, not approval of a fixed
source list or permission to bypass a phase gate. Preserve the required owner
approval of the fixed source list before collection, along with all later
parameter decisions, actual-evidence requirements, and scientific criteria.
Use credentials only through the environment. Preserve existing work and
history. All coordinator and worker usage shares the existing spending ledger,
with the configured limits of $50 per run and $300 for the project.
<!-- substancenet-throughput-override:end -->


Recovery and handling of incidental website credentials
I authorize recovery from the Mapbox credential copied into four CMS.gov responses in unpublished commit 7a82898. Complete this recovery before launching source workers, then resume the remaining source investigations. Do not stop solely because this repair has not yet been performed.
For this recovery, the following instructions override the ordinary immediate-stop, no-history-rewrite, and every-download-must-be-public rules. This authorizes removing the detected credential from publishable work. It does not authorize publishing or using it, disabling push protection, or changing already published history.
Preserve the original local history, unfinished changes, untracked evidence, and relevant worker artifacts in a private backup outside the repository and its worktrees. Restrict access to the substancenet account. Keep the spending ledger unchanged. Do not print credential values or include them in model prompts or reports.
Inspect the latest fetched origin/main. Confirm the contaminated commit is unpublished. Preserve every published commit, including the status update, and all current owner rulings. Keep OVERRIDES.md exactly as fetched from GitHub.
Rebuild the useful unpublished work on top of the latest origin/main, excluding the contaminated history. Local resets, replay, or replacement commits needed for this scoped repair are authorized after backup. Do not merge the contaminated branch into the replacement. A later deletion commit is insufficient. If the original contaminating commit is already published, do not rewrite the remote under this authorization; report that specific finding.
Retain affected original responses byte for byte in private quarantine. Publish explicitly labeled sanitized evidence copies with only the incidental credentials redacted. Preserve dataset values, terms, source notices, and unrelated content. Record original and sanitized hashes separately, along with sizes and redaction counts/methods. Update references honestly; sanitized bytes are not original downloads. Preserve the actual execution provenance of prior tests.
Scan every newly reachable unpublished Git object, generated report, and preserved artifact that may be reimported for the detected credential and Mapbox secret-token patterns. Report paths and counts without token values. Verify that the contaminated commit is not an ancestor of the clean HEAD. Publish only the clean main branch through the supervisor's normal publication tool. Do not push backups, tags, or all refs, and do not force-push.
Record the incident, recovery actions, clean replacement commit, and remaining technical work in STATUS.md and the run report. Confirm ordinary publication succeeds, then continue unblocked sources without requesting another authorization for this same incident.
For future incidental website-infrastructure credentials, perform the same quarantine, minimal redaction, provenance recording, and unpublished-history repair automatically. Scan downloaded website responses before committing them. This standing authorization applies to credentials carried by fetched website content; it does not classify project credentials supplied through the environment as third-party content or authorize changing scientific data values.


Prepare the fixed-source-list proposal for my review now.

For the purpose of preparing this proposal, unresolved technical deferrals do not require further access testing. This overrides the requirement in specification section 2.9.4 to wait until no row waits on anything before proposing the list.

List all 52 Ready sources, the one Out source, and all eight Deferred sources. For each Deferred source, state the remaining technical barrier, what data would be absent from the first collection, and whether a concrete next access attempt exists.

Recommend an initial source list and write one question asking me to approve that list and decide the disposition of the Deferred sources. Do not silently exclude a source or relabel a technical deferral as Out.

Run the applicable access-test checks and report unresolved gaps honestly. Update SUMMARY.md and STATUS.md so their current sections agree.

Do not begin collection before my source-list ruling. Do not repeat failed requests without a new route or changed access.
