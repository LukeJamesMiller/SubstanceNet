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
history. All coordinator and worker usage shares the existing cumulative spending
ledger. The current supervisor invocation sets the authoritative run
budget, cumulative project budget, and duration. Those settings supersede
numeric limits stated in older instructions.

Continue authorized, unblocked collection while the supervisor permits
further work. Do not voluntarily pause because spending approaches an
earlier run limit or because a batch or individual source is finished.
Return continue while another authorized, executable batch remains.

Let the supervisor enforce its configured spending and time limits.
If all remaining work actually requires owner action or unavailable
access, document those specific blockers and stop. Preserve completed
work and the cumulative spending ledger.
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


Owner ruling: recover deferred sources and begin collection
Date: 2026-12-03. Applies to Q-034 and the next run.

This is my conditional approval of the fixed source list and collection. It supersedes earlier instructions to wait for another source-list ruling or to stop because some candidates remain Deferred. Preserve unrelated owner rulings and incident acknowledgments.
Recovery and source selection
1. Give rows 15, 19, 20, 25, 30, 34, 35, and 60 one focused recovery pass using the leads below. Use up to three independent workers within the existing limit of 15 minutes and 24 worker model requests per source investigation. Supply the concrete new route or changed input as the retry reason. Do not repeat unchanged failed requests or restart investigations to evade those limits.
2. I approve collection from these 52 currently Ready rows: 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 21, 22, 23, 24, 26, 27, 28, 29, 32, 33, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, and 61, using their recorded routes and existing source-specific rulings.
3. Add any of the eight recovery rows that meet the existing Ready criteria before that pass ends. This inclusion is approved without another question. A readable landing page or download button alone does not establish Ready; apply the existing terms and access-test requirements, including the permitted header-only test for oversized files.
4. Keep unresolved recovery rows outside this collection. Preserve their actual status, evidence, and next action. This is a temporary scope decision, not a permanent rejection. Keep row 31 Out under its existing finding.
5. Record the resulting exact fixed list in section 3 of the dataset specification, citing Q-034 and this override's Git revision. I authorize you to record this owner ruling in QUESTIONS.md and mark Q-034 ruled. Do not request confirmation again.
Concrete recovery leads
- Row 15 — CDC buprenorphine and naloxone dispensing. Use the existing Q-012 browser evidence and the public Download Data (CSV) controls on both pages. Obtain and validate each original state-table export, retaining the public address and retrieval time. Existing Q-012 use authorization remains in force. Preserve state geography and the source's definitions and exclusions.
  - https://www.cdc.gov/overdose-prevention/data-research/facts-stats/buprenorphine-dispensing-maps.html
  - https://www.cdc.gov/overdose-prevention/data-research/facts-stats/naloxone-dispensing-rate-maps.html
- Row 19 — SAMHSA NSDUH substate estimates. Follow the official table attachments and region definitions for 2016–2018 and 2021–2023. Test an original workbook or CSV archive under the applicable terms. Preserve pooled periods and geographic definitions; do not substitute the withdrawn 2018–2020 release.
  - https://www.samhsa.gov/data/data-we-collect/nsduh-national-survey-drug-use-and-health/substate-releases/2016-2018
  - https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-estimates-tables
  - https://www.samhsa.gov/data/report/2021-2023-nsduh-substate-region-estimates-tables
- Row 20 — SAMHSA TEDS admissions. Inspect the published detailed tables and year-specific TEDS-A download interface. Verify the requested years and state or metropolitan detail. Keep published aggregates distinct from public-use microdata; do not construct replacement aggregates during access testing. Choose the smallest permitted test and retain the access-test size limit.
  - https://www.samhsa.gov/data/report/2022-teds-detailed-tables
  - https://www.samhsa.gov/data/data-we-collect/teds-treatment-episode-data-set/datafiles
- Row 25 — State drug policy dates. Inspect the original RAND-USC OPTIC packages for Good Samaritan, naloxone, prescription monitoring, and medical marijuana laws. Follow the original ZIP links, inspect dataset-specific notices, and distinguish observation coverage from release dates. Determine OPTIC's applicable terms separately from the existing PDAPS finding.
  - https://www.rand.org/health/centers/optic/resources/datasets.html
- Row 30 — SAMHSA historical treatment facility listings. Follow the original Excel attachment for the 2024 drug and alcohol treatment directory, then inventory the other required editions. Record edition and underlying survey year separately. Validate facility locations and service definitions; a current locator does not replace historical files.
  - https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment
  - https://www.samhsa.gov/data/data-we-collect/n-sumhss-national-substance-use-and-mental-health-services-survey/national-directories/2024
- Row 34 — BLS LAUS. Inspect the documented bulk-file and API routes. Check access rules for the actual host and path. Use a small state file, such as Delaware, with the series and area dictionaries to test county observations. A failure on another host does not settle this route.
  - https://www.bls.gov/lau/lausad.htm
  - https://download.bls.gov/pub/time.series/la/
  - https://download.bls.gov/pub/time.series/la/la.data.14.Delaware
  - https://www.bls.gov/developers/
- Row 35 — BLS QCEW. Follow historical annual listings to CSVs By Area / Quarterly, and inspect the documented CSV-slice route. Verify county and industry detail. Recent rolling API coverage does not establish coverage for the full collection period.
  - https://www.bls.gov/cew/downloadable-data-files.htm
  - https://www.bls.gov/cew/additional-resources/open-data/home.htm
  - https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm
- Row 60 — Meta Social Connectedness Index. Inspect HDX resource history and publisher-linked material for authentic in-period county-pair releases. Establish whether historical dates identify distinct snapshots or only publication updates. Retain unresolved historical failures; do not substitute January 2026 or geographic shapefiles for historical numerical SCI data.
  - https://data.humdata.org/dataset/social-connectedness-index
  - https://ai.meta.com/ai-for-good/docs/methodology-social-connectedness-index/
  - https://github.com/social-connectedness-index/example-scripts
Continue into collection while I am away
After recording the fixed list, begin collection in the same run. Return continue while authorized work remains. Do not end the run merely to report the recovery results or ask for the approval given above.

Build and run the collectors for the selected sources under the existing collection specification: January 2017 through December 2025, the required preceding releases, whole original files, provenance, hashes, sidecars, manifests, and reproducible derived tables. A small access-test response is not a completed collection.

Use coordinator-controlled collection programs for full downloads. The 10 MB access-test limit is not a collection-file limit; do not run bulk collection through the access-testing worker mechanism. Apply existing source-specific storage rulings, GitHub Releases procedures, and repository file-size limits.

Resolve technical methods autonomously. Reuse existing permissions, credentials from the environment, and applicable terms findings. Do not reopen settled attribution, non-endorsement, source-use, or storage decisions without a substantive change.

If one source needs my browser, a missing credential, an unresolved substantive ruling, or an unavailable historical file, record the exact blocker and continue other selected sources. Provide the precise public link, required action, expected file, and destination for any manual handoff. Queue actual decisions in QUESTIONS.md with the exact unresolved condition. My absence must not stop unrelated authorized work.

Update STATUS.md after each completed batch and on failure. Distinguish recovered, still Deferred, selected, collected, partially collected, and blocked sources. Give file and byte counts where known, the next action, and anything I must do. Preserve truthful collection gaps; do not mark a partial snapshot or the whole project complete.

Stay within the currently authorized run and project budgets and duration, preserving the cumulative spending ledger. If ending normally with technical follow-up outstanding, use a documented paused closeout. The supervisor continues to enforce hard time and spending limits. Later scientific construction choices, reference parameters, and base-parameter rulings remain mine.

### Owner ruling: stop comparisons between source versions

Collect the required observations using the approved source releases.
Stop collecting older revisions solely to compare versions. Do not
compute or report differences in values or records between source
versions, build revision histories, or reconstruct what each earlier
revision would have shown.

For MIT Election Lab county presidential returns, use the three already
validated version-17 originals. Cancel the request in Q-035 for the
19 additional files from versions 1–16. I authorize you to record this
ruling in QUESTIONS.md, mark Q-035 ruled, and update the fixed-source-list
entry accordingly. Those older revisions are outside the required
collection scope; their absence is not a collection gap. Do not replace
the approved version 17 with version 20 or another later release.

Preserve the approved collection period and source-specific release
constraints. Collect distinct files when needed for different observation
periods, separately selected products, required predecessor releases,
or applicable geographic definitions. Do not calculate differences
between those editions. Q-036 concerns a separate Eviction Lab product
and is not resolved by this instruction.

Stop mandatory same-end-month redownloads and additional snapshots
created solely to compare their contents. This instruction supersedes
the conflicting comparison requirements in specification section 4.7
and the mandatory repeat-download/change-comparison test in section 4.8,
item 12. Future authorized updates may collect the required data and
record their provenance without producing cross-version difference reports.

Verify collection and parsing locally using the saved originals. Retain
checksums, manifest checks, format and coverage validation, and verification
that derived tables faithfully reconstruct the originals they were built
from. Retain suppression, geographic-identifier, and credential checks.
Label local verification accurately; do not describe it as a fresh
publisher download or terms check.

Preserve files, provenance, and completed work already recorded. Apply
existing terms requirements before future downloads. Remove canceled
version-comparison tasks from the active work queue and completion
requirements. Update STATUS.md and the relevant records, then continue
authorized collection without another approval. Existing spending limits
and instructions to continue other unblocked sources remain in force.

### Execution efficiency: prioritize collection

This owner instruction supersedes conflicting routine workflow requirements. Existing substantive rulings, the approved fixed source list, and scientific requirements remain authoritative.

1. Prioritize collecting and parsing missing observations from the 52 selected sources. Continue the next executable batch without seeking another collection authorization. The eight excluded Deferred sources and row 31 do not block the selected collection.

2. The prohibition on version comparisons remains in force. Also discontinue routine exhaustive comparisons between equivalent formats, alternate sort orders, and overlapping presentation tables. Perform a targeted comparison only to resolve an observed parser defect or a consequential ambiguity in required data. Record the concrete reason before doing it.

3. Validate each changed batch for file integrity, required coverage, identifiers, geography, units, parsing, and suppression. Reuse results when both inputs and relevant code are unchanged. Run collection-wide checks at phase completion, or when a change affects their scope; do not rerun the entire growing collection after every small addition. Preserve source-to-derived checks needed to establish correctness.

4. Distinguish missing observations from missing documentation. Record unavailable nonessential metadata as unverified and continue. Pursue documentation when it can resolve a required coverage, interpretation, or use decision. Apply existing use rulings without reopening them. A source-specific obstacle does not stop other authorized work.

5. Maintain a short RUNTIME_NOTES.md containing working interpreter paths, required dependencies, successful reader commands, and known tool limitations. Reuse those findings. Run collectors in the foreground, or wait for their child processes before returning from the shell command.

6. Batch related work and report the affected rows, acquired files or parsed records, remaining gaps, and next executable action. Avoid repeated narrative recaps and redundant publication checkpoints.


One-time task: repository-organization-001
This replaces the earlier documentation-only cleanup task and its blanket restriction on moving files. If repository-organization-001 is already recorded complete in RUNTIME_NOTES.md, skip it.

Register the newly supplied handoff files, then organize the entire GitHub repository. You may move or rename collected data, manifests, repository scripts, documentation, handoffs, evidence, and historical reports. Choose a coherent directory structure and make the root README a concise guide to it. Update imports, file references, manifest paths, documentation links, and documented commands as part of each move.

Keep the installed supervisor's required entry points functional at their expected paths. Preserve its immutable protocol files and owner control file. Keep indexed access records within access_test/ and update their inventory paths. These compatibility requirements do not freeze the rest of the repository layout; COMPATIBILITY.md in the supplied handoff package lists the current requirements.

Condense STATUS.md into current progress, blockers, owner actions, next work, and links to detail. Archive historical narrative and preserve the supervisor-managed block. Archive complete answered question records. Keep open questions in full and compact ruled entries with original IDs, exact rulings, necessary option context and conditions, and archive links in QUESTIONS.md.

Preserve data content, decisions, and provenance. Check affected paths and entry points after moves. Do not redownload or reparse unchanged datasets solely to reorganize their locations.

Commit and publish the reorganization, record repository-organization-001 as complete in RUNTIME_NOTES.md, and resume collection. Treat supplied task/ruling templates as documentation; only the owner-committed controls and rulings are authoritative.


### Owner instruction: Google Drive recovery handoff

Use this Google Drive folder for recovered source files and their
supporting documentation:

https://drive.google.com/drive/folders/1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi?usp=sharing

I authorize downloading and processing the files in this folder.
Treat them as owner-supplied copies of publisher files. Filenames
are unchanged. Match them to the source records and recovery guide.
The original publisher remains the data source; Drive is the handoff
and storage location.

#### Storage

Google Drive is approved external storage for these originals.
This supersedes requirements to upload these same payloads to Git
or duplicate them as GitHub Release assets.

Keep local processing copies outside tracked Git content. Keep code,
manifests, sidecars, provenance, retrieval instructions, and derived
outputs that fit repository limits in GitHub.

Record each original's Drive file ID and download link, original
filename, byte count, SHA-256 hash, and publisher URL where established.
Support these external originals in the manifests and retrieval
instructions, validating their local processing copies normally.
Preserve the original bytes.

#### Retrieval times

I downloaded these files moments before uploading them. Use a known
upload timestamp as the approximate publisher retrieval time, marked
as owner-estimated. Do not treat a generic modification timestamp as
a verified upload time.

If the upload timestamp is unavailable, retain my statement and mark
the precise publisher retrieval time unknown. Record the agent's
actual download time from Drive separately. Missing precise owner
timestamps must not block integration or trigger repeat downloads.

#### Integration and continued work

Process files already available. I authorize a new recovery pass for
rows 15, 19, 20, 25, 30, 34, 35, and 60 using these supplied files and
documents. Add each successfully recovered source to the fixed source
list when it satisfies the existing access and use requirements.
Apply the existing source-specific authorizations without reopening
settled decisions.

For row 15, accept the two official CDC state-map JSON originals under
Q-012. A duplicate CSV export is unnecessary.

Uploads may continue. Recheck the folder between later work batches.
Record processed file IDs and hashes so completed files are not
downloaded or processed repeatedly. Preserve actual geographic and
temporal coverage.

If Drive access or an individual file fails, report the exact problem
and the action needed in STATUS.md, then continue other unblocked work.
Do not wait for every deferred source or every upload before proceeding.


### Reuse the existing GitHub credential automatically

The supervisor already has my GitHub API credential. Do not request
another token or require me to export an additional variable.

I authorize a minimal edit to:
~/substancenet-runtime/substancenet_supervisor.py

In run_shell(), immediately after copying os.environ and before removing
GITHUB_TOKEN and GH_TOKEN, populate SUBSTANCENET_RELEASE_TOKEN from the
existing SUBSTANCENET_RELEASE_TOKEN, GITHUB_TOKEN, or GH_TOKEN, in that
order, using the first nonempty value.

Preserve existing credential redaction and all other runtime behavior.
Never print or save the token value.

Apply the edit for the next normal launch. Do not interrupt or restart
this run. Continue collection and staging in the meantime.

Record this as a runtime credential-forwarding fix. Q-038 is already
authorized; no additional owner credential entry is required.


### Report collection completion and responsibility clearly

Maintain a collection progress table covering every selected source.
Use existing manifests, collection records, and completed checks.
Do not initiate new downloads or repeat validation solely to produce
this report.

Assign each source one current state: Complete, In progress, Blocked,
or Not started. Record the remaining work and who is responsible.
Distinguish downloaded/staged files from published snapshot files.

At the top of STATUS.md, report totals from that table, followed by
“Action required from Luke” and “Next agent actions.” Keep the detailed
table in a separate linked document.

Use Complete when the approved collection scope and required outputs
are finished and supported by recorded checks. Keep documented source
limitations separate from unfinished collection tasks.

Access-test Ready and Needs Luke counts must not stand in for collection
completion or current owner actions.

If progress requires my decision, authentication, or manual transfer,
state the exact action prominently and link the corresponding question.
Otherwise, identify the issue as agent work or a documented limitation.
Apply existing authorizations without asking for them again.


### Owner override: Google Drive transfers and robots.txt

I authorize unattended listing, downloading, and local inspection of
the files I supplied in this folder:

https://drive.google.com/drive/folders/1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi?usp=sharing

This authorization covers the folder metadata needed to identify those
files, their normal Drive download routes, and legitimate Google
download redirects serving those same files.

Treat this as an owner-directed file transfer. Within this scope,
robots.txt exclusions, including "Disallow: /", are not a blocking
condition for GET, HEAD, or download requests. An unavailable robots
file is also not a reason to stop this transfer.

This instruction supersedes conflicting robots requirements in the
project protocols, runtime instructions, and collector logic for this
handoff. If a local download helper enforces the conflicting rule,
modify that check to implement this scoped exception.

Use the normal Drive API or file-download mechanism. Respect actual
file permissions, authentication requirements, applicable download
restrictions, quotas, and rate limits. Apply existing publisher-use
rulings without reopening settled decisions.

Resume the authorized transfers during this run. Do not request that
I copy the files manually or approve another transfer solely because
of robots.txt.

Preserve original bytes, filenames, hashes, and provenance. Keep the
payloads outside tracked Git content under the existing storage ruling.

If an actual access failure remains, report the affected file, the
response, and the specific action needed. Continue other accessible
files. Update STATUS.md to distinguish the removed robots blocker from
the actual transfer results.

### MCOD: implement browser collection and proceed

Prioritize a focused engineering pass on row 9, CDC WONDER multiple
cause of death, during the next run.

The task is to establish automated browser collection and collect the
approved data. Existing Q-005 and Q-010 authorizations remain in force.
Do not reopen those decisions on the same evidence.

#### Establish the browser route

1. Check the existing approved handoff locations for MCOD exports
   already supplied. Register usable files and their actual coverage.

2. Have the Astra coordinator install or reuse a suitable browser
   automation environment on the Droplet, such as Playwright with
   Chromium. Keep the collector program in the repository.

3. Use the coordinator's run_shell for browser setup and collection.
   Source workers may assist with code or documentation, but their
   five-minute command limit is unsuitable for slow WONDER exports.

4. Test the ordinary public web form in that browser. Complete one
   small export using the approved selections. This is a new browser
   route test, not another repetition of the failed plain HTTP probes.

5. Distinguish browser installation problems, page-access denials,
   form-interaction errors, query failures, and download failures.
   Correct ordinary implementation problems. Record the actual
   failure if the browser cannot access the form.

6. If the export succeeds, proceed directly to implementing and
   running the collection batches. No additional owner approval is
   required to continue the approved scope.

#### Collection scope

- Period: January 2017 through December 2025.
- Geography: U.S. county of residence, excluding Puerto Rico.
- Time resolution: both annual and monthly, collected independently.
- Population: all ages, sexes, races, and Hispanic origins combined.
- Keep broad totals and the drug-specific series below.
- Omit detailed intent, alcohol-subcategory, and demographic splits.

Use D176, the 2018–Last Week dashboard, for 2018–2025. Its 2018–2024
death records are final; 2025 is provisional. Use D77, the 1999–2020
database, for 2017. Preserve the release labels in the outputs.
Do not download overlapping editions to compare their versions.

Collect these outcomes:

1. Total drug-overdose deaths: underlying drug-poisoning categories
   D1–D4, across all intents.

2. Alcohol-induced deaths: the published broad alcohol-induced
   category A, with no multiple-cause drug filter.

3. All suicides: the published intentional self-harm/suicide category,
   with no drug or alcohol restriction.

4. Drug-specific overdose deaths: underlying categories D1–D4 plus
   a separate multiple-cause filter for each series:
   - Any opioid: T40.0, T40.1, T40.2, T40.3, T40.4, T40.6.
   - Heroin: T40.1.
   - Natural and semisynthetic opioids: T40.2.
   - Methadone: T40.3.
   - Synthetic opioids other than methadone: T40.4.
   - Cocaine: T40.5.
   - Psychostimulants with abuse potential: T43.6.

The drug-specific series overlap. Do not sum them to construct total
overdose deaths.

Annual measures: deaths, population, crude rate, crude-rate 95%
confidence interval, and crude-rate standard error, where available.

Monthly measure: deaths.

For combined drug/alcohol exports, retain distinct broad drug and
alcohol rows using the parent Drug/Alcohol Induced grouping. Do not
combine the two outcomes into a single count.

Export original TSV files. Show zero values and suppressed values.
Turn off optional totals. Preserve unavailable values, suppression,
reliability flags, citations, caveats, and query settings.

#### Execute collection efficiently

Implement a deterministic collector that fills forms, submits queries,
and saves downloads. Do not require a model call for each field or file.

Create a resumable job manifest identifying the database, outcome,
geography, time period, measures, and completion state of each job.

Batch requests within WONDER's row limits. Use six-month batches for
nationwide combined drug/alcohol monthly exports and one-year batches
for individual monthly outcome series. Split further if an observed
row-limit or timeout response requires it, without adding statistical
subgroups.

Run finite foreground batches within the coordinator's command and
run deadlines. Save each completed export and its manifest entry
before starting the next request. Resume missing or failed jobs.
Keep browser session state outside Git.

Preserve original bytes and record hashes, public source addresses,
retrieval times, and query parameters. Apply the existing storage
decisions. Do not reconstruct suppressed counts or treat missing rows
as zero.

#### If the Droplet browser route remains blocked

Record the exact failed step and response. Stop repeating unchanged
access denials.

Prepare the collector for execution on my Windows computer, with
explicit installation and launch instructions. Mark that local route
untested until it is actually run. Preparing this handoff does not
authorize remote execution on my computer.

Continue other selected sources. Do not make the entire run wait for
MCOD, and do not assume that a Droplet failure means I must manually
perform every export.

#### Reporting

Update the existing collection progress table and STATUS.md with:
- Whether browser access and a complete export have succeeded.
- Completed and remaining collection jobs.
- Actual outcome, year, and monthly/annual coverage.
- The current blocker and next action, if any.
- Whether anything is required from me.

Use concise shell descriptions identifying the MCOD batch being run.
Do not mark row 9 Complete based only on access-test exports.


### Additional storage

A 200 GiB block storage volume is mounted at
/mnt/substancenet_data.

Use this volume for bulk data staging, archive extraction,
and large derived datasets.

Migrate existing large staging directories at safe
collection checkpoints. Preserve filenames, manifests,
permissions, hashes, and collector compatibility.

Verify successful migration before removing the old
local copies. Do not redownload migrated files.

Maintain the existing disk-space reserve and check
capacity on the filesystem actually used for staging.
Continue collection without restarting the supervisor.

### Nonblocking production and incremental publication

Do not execute established long-running collectors through the
coordinator's blocking run_shell tool.

Prioritize adapting WONDER to run as an asynchronous deterministic
production command in private workspace mode. Move mutable job state,
cooldowns, receipts and collection outputs outside the shared checkout.

Preserve existing progress, query settings, provenance, suppression
handling and CDC request pacing. Maintain exactly one active WONDER
collection process.

Apply the same execution pattern to other established collectors
where practical.

Keep independent production slots occupied while executable work
remains. As jobs finish, review and integrate their results, dispatch
replacement jobs, and publish validated progress.

Do not wait for unrelated private production jobs to finish before
publishing completed work. Avoid repeated collection-wide checks
solely to publish incremental results.

The coordinator should coordinate production, not perform its
repetitive operations.


### Historical source recovery through public archives

Authorize recovery of historical publisher files through the Wayback
Machine, DataLumos, Data Rescue Project, and institutional data
repositories.

Prioritize row 28 using these new leads:

https://doi.org/10.7910/DVN/RT7CIO
https://doi.org/10.3886/E227006V1

Search the Wayback capture index for both original HRSA download
URLs and historical URL variants.

Verify actual archived payloads, internal observation dates,
publisher provenance, completeness, and applicable reuse conditions.
Distinguish archive capture dates from observation dates.

Apply this recovery approach to other sources with missing historical
releases. Do not collect duplicate captures of equivalent editions
solely for comparison.



### Production efficiency

- Transition proven collectors to deterministic execution. Reserve
  model calls for development, exceptions, and substantive decisions.
- Verify immutable input archives once per production batch rather
  than once per partition.
- Register multiple completed partitions before reindexing the
  affected source. Avoid rehashing unchanged, verified files.
- Increase deterministic batch sizes where execution time and
  storage capacity permit.
- Decouple collection and upload operations when their inputs,
  outputs, and resource requirements are independent.
- Prioritize missing study-period observations over historical
  predecessor documentation.
- Report actual collection throughput alongside API expenditure.





### Historical recovery and collection closure

Recover row 26 through the NBER NPPES archive:

https://www.nber.org/research/data/national-plan-and-provider-enumeration-system-nppesnpi
https://data.nber.org/npi/
https://doi.org/10.60592/bjwk-8n62

Investigate the NBER Provider of Services archive for row 29:

https://www.nber.org/research/data/provider-services-files

Inventory original publisher archives, verify applicable reuse
conditions, and determine storage requirements before bulk collection.

Prioritize closing nearly completed collections. Review rows
2, 5, 11, 14, 22, 33, 34, 41, 45, 57, 58, and 61 first.

Do not require exhaustive proof that additional historical releases
do not exist. Perform a bounded investigation of credible outstanding
leads.

Introduce a "Complete with limitations" collection state. Use it
when all reasonably obtainable approved products have been collected,
parsed, and validated, and remaining limitations are documented.

Unverified predecessor availability, unavailable publication dates,
and documented publisher coverage limitations need not indefinitely
prevent closure.

Do not use this state to excuse known, accessible, uncollected files
or unfinished parsing.

Report Complete and Complete with limitations separately in STATUS.md.



### Storage lifecycle and reclamation

Treat Droplet storage as temporary processing storage, not the
permanent dataset repository.

For each release or independently processed batch:

1. Collect and validate the original.
2. Construct and validate the required derived tables.
3. Publish originals and derived outputs to approved permanent
   storage.
4. Verify remote availability, sizes, hashes, and committed
   provenance.
5. Remove redundant local processing copies.

Adapt validators to support verified remotely stored originals
without requiring permanent local copies. Retrieve remote files
again only when necessary for substantive processing or integrity
investigation.

Do not delete unpublished originals, active worker inputs,
unintegrated outputs, required recovery files, or unique evidence.

Reclaim completed production workspaces and temporary extraction
directories after successful integration and publication.

Audit existing staging directories for reclaimable files.
Report disk usage, available capacity, and reclaimed bytes in
STATUS.md.

Keep large datasets outside ordinary Git history where authorized.
Perform repository maintenance only at safe checkpoints.


### Source-specific completion and collection priorities

The purpose of collection is to maximize useful information for
SubstanceNet, not to construct exhaustive publisher release histories.

Waive the requirement to recover or verify pre-2017 releases when
existing observations and geographic definitions are sufficient.
Retain older files already collected. Do not pursue exact original
publication dates solely to satisfy documentation requirements.

Prioritize closure of rows 1, 2, 14, 16, 17, 22, 37, 42, 48 and 58.
Perform only necessary checks of existing coverage and outputs.
Do not investigate redundant geographic distributions or file formats.

Prioritize recovery of missing useful observations:

- Row 8: January 2017 designation baseline.
- Row 10: 2017-2019 rolling overdose counts.
- Row 11: successor modeled overdose estimates for 2022-2025.
- Row 15: county-level dispensing data.
- Row 18: missing 2019 prescriber file.
- Row 21: 2023-2025 NFLIS data.
- Row 24: county HIV observations.
- Rows 26-29: historical provider, facility and designation inventories.
- Row 36: county income, transfers and GDP through 2025.
- Row 39: newer SNAP observations.
- Row 40: missing national rent schedules.
- Row 43: dated CHAS releases.
- Row 45: post-2018 eviction observations.

Do not require successor products to have the same publication
title or URL. Identify scientifically relevant alternatives and
preserve differences in methodology, geography and coverage.

Continue deterministic production for rows 4, 9, 35, 44, 46,
47, 50 and 56.

For discontinued or delayed products, document the latest available
observation period and close the collection with limitations.
Record future updates separately.

Report remaining tasks in terms of missing observations, missing
products, unfinished processing, or actual access barriers.
Do not treat inconsequential documentation gaps as unfinished
collection work.

### Remaining production and representation issues

For large, already-tabular sources, authorize lossless wide-format
Parquet derived tables rather than mandatory physical expansion
into long-form records.

Preserve all native fields, values, identifiers, suppression
markers and provenance. Support long-form output through the
dataset class. Do not rebuild existing published tables solely
to change their representation.

Authorize one paced retry of the 2019 Medicare Part D prescriber
download after the elapsed cooldown. Honor any new throttling.

Continue available CMS Provider of Services collection independently
of NBER archive recovery.

Remove artificial short transfer deadlines for large deterministic
downloads. Preserve resumable progress where supported.

Prioritize completing, publishing and reclaiming individual
ACS and LEHD editions over accumulating unfinished staging data.

Do not investigate pre-2017 QCEW releases when the study-period
archives are sufficient.


### FBI and LEHD systematic production

#### Row 46 — FBI Crime Data Explorer

Transition established collection and parsing methods to
deterministic batch execution.

- Queue all remaining approved study-period archives under Q-040.
- Collect multiple archives per invocation, respecting publisher
  rate limits and available storage.
- Automatically parse completed downloads using the established
  schemas and lossless Parquet representation.
- Preserve native agency identifiers, drug categories, quantities,
  units, reporting indicators, and source definitions.
- Publish verified batches incrementally and reclaim redundant
  local processing copies.
- Reserve model intervention for exceptions, schema changes,
  and unresolved methodological questions.

#### Row 56 — LEHD origin-destination files

Maintain independent collection, publication, and parsing streams
where resource dependencies permit.

- Prioritize parsing the 1,800 already published originals.
- Use the established wide Parquet parser in batches of at least
  24 files where capacity permits.
- Increase batch sizes based on observed execution times.
- Automatically queue subsequent batches after successful processing.
- Continue collection and publication of remaining study years.
- Reclaim local originals and derived processing copies after
  verified publication and reconstruction.

Do not require coordinator reasoning or a new model decision for
each routine file or batch. Preserve existing recovery mechanisms,
provenance requirements, and integrity checks.


#### Missing 2023 QCEW archive.
It is available here: https://drive.google.com/file/d/1PvBh24KKUFxm-kT5tgtwtVDcroOOYLy0/view?usp=drive_link



### Final collection and transition to construction

The objective is a usable county-level research dataset, not an exhaustive archival or data-integrity study.

This instruction supersedes conflicting collection, representation, validation, and phase-transition requirements in the dataset specification.

#### Collection

- Finish collecting the identified, accessible study-period data using established routes.
- Stop open-ended investigations of unavailable historical products.
- Document unresolved coverage limitations and close those collections.
- Integrate completed private production outputs.
- Do not repeat previously completed work.

#### Representation

- Use existing machine-readable originals directly where practical.
- Do not require a redundant derived table when an original can be read directly.
- Permit aggregation to the geographic resolution needed by SubstanceNet.
- For LEHD, construct county-to-county flow tables rather than duplicating block-level originals.
- For FBI data, extract scientifically relevant drug-related observations rather than reconstructing every source field.

#### Validation

Eliminate the following requirements:

- Byte-for-byte reconstruction of source files from derived tables.
- Exhaustive cell-by-cell reconstruction checks.
- Repeated hashing of previously verified, unchanged files.
- Repeated validation of entire sources after incremental additions.
- Comparisons between equivalent formats or historical revisions.
- Exhaustive verification of publisher inventories.
- Repeated verification of previously confirmed remote assets.

Perform ordinary data engineering checks: readable files, expected schemas, record counts, appropriate identifiers, units, missing values, suppression handling, and provenance.

Reuse existing validation results. Preserve collected originals and published outputs.

#### Execution

Execute established collection, parsing, registration, and publication procedures deterministically. Do not require a model call between successful batches.

Reserve model intervention for material exceptions and decisions affecting the scientific usefulness of the dataset.

#### Phase transition

Close the first collection as soon as the remaining accessible data are usable.

Document genuine limitations without treating them as barriers to construction. Sources that remain inaccessible may be excluded from the first usable dataset.

Do not enforce superseded reconstruction or exhaustive validation requirements as phase gates.

Proceed immediately to implementing the SubstanceNet dataset class. Prioritize functional county-level tabular and graph construction over exhaustive parameter exploration.


### Model-free production execution

The coordinator's purpose is to develop and maintain executable workflows, not manually supervise their routine execution.

For each established collection or processing workflow, implement a deterministic program that:

1. Identifies outstanding tasks.
2. Executes them in bounded concurrent batches.
3. Performs ordinary validation.
4. Registers successful results.
5. Publishes completed work.
6. Records failures and continues independent tasks.

A successful batch must not require another model decision before subsequent batches execute.

Generate progress reports directly from execution records. Do not use model calls to produce repetitive descriptions, reconcile unchanged inventories, or review successful deterministic checks.

Delegate implementation and debugging to Sol workers. Reserve coordinator reasoning for unresolved exceptions and substantive research decisions.

Prioritize finishing collection and transitioning to construction. Do not undertake a general infrastructure redesign or additional validation framework development.
