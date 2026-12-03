# User Overrides

## Supervisor Settings

| Setting | Value |
|---|---|
| Acknowledged credential incidents | da57bab |

## Instructions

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
