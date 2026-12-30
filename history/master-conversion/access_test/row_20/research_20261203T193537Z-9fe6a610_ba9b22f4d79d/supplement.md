# Row 20: SAMHSA Treatment Episode Data Set, admissions — HHS metadata history

**Deferred.** The HHS history adds no direct first-party distribution link or product terms. Both records point to the same SAMHSA 2022 annual report page that previously returned HTTP 403. No data request was made. This supplements the [row 20 access record](../research_20261203T022819Z-35c5d659_0d8801ba93bb/record.md).

## Request and findings

The retained [2022 report archive profile](https://healthdata.gov/api/views/rjf5-hf6f.json) identifies the history view for the [HHS report listing](https://healthdata.gov/d/jqdg-y95v). The [HHS history request](https://healthdata.gov/resource/rjf5-hf6f.json?$limit=20) at `2026-12-03T20:32:18.486310+00:00` returned HTTP 200 and 4,462 bytes of JSON. The [unchanged response](evidence/report-history.body) has SHA-256 `261919633594ced94e450bccf0af980f9653ce03361dd76c6eec5d51b8e4551d`. The [request log](requests.jsonl) records the full receipt.

The history returned two records, matching the retained profile count. The July 30, 2025 entry reports no changes. The September 5, 2025 entry adds only `Harvest Source Title`, `Harvest Source URI`, and `Last Harvest Performed`. Neither entry reports published metadata updates or deletions. Both column-level metadata lists and both column-level change lists are empty. The archive link, official source descriptor and September harvest URI all point to the [SAMHSA 2022 TEDS annual report](https://www.samhsa.gov/data/report/2022-teds-annual-report). The only other address is the [HHS history view](https://healthdata.gov/d/rjf5-hf6f) itself. Neither record lists a report attachment, a detailed table file, or a public-use file. These are catalog history dates, not report release dates or evidence of revised observations.

## Terms and next step

The [history](https://healthdata.gov/resource/rjf5-hf6f.json?$limit=20) says “Public - No restrictions on access”. It supplies no product license or reuse statement. This access label does not establish the terms for publishing the underlying data. Ordinary citation and non-endorsement are owner-approved; no new product condition or required owner action was identified. The [prior request log](../research_20261203T022819Z-35c5d659_0d8801ba93bb/requests.jsonl) records HTTP 403 on the report page and product terms lead. Neither was retried.

The retained [HHS catalog robots file](../../row_12/evidence/hhs-robots.txt) ([address, UTC time and hash](../../row_12/requests/hhs-robots.json)) permits the tested path and states “Crawl-delay: 1”. The one request used the Q-002 User-Agent. It started more than one second after the latest retained row 19 HHS history request. No redirect was followed. The robots file applies to the HHS catalog host, not SAMHSA.

Wait for a newly identified official attachment or a material change in access. Verify applicable product terms and host rules before a numerical test, then check state and metro coverage, release dates, suppression and file size. The new history does not verify any of those facts. No owner question is proposed.

## Verification

- [Adapted row 19 history probe](history_probe.py): one HTTP 200 metadata response. No numerical file, credential, agreement or manual handoff was used.
- `python3 -B validate_history.py` passed. The [offline validator](validate_history.py) checked the receipt, byte count, SHA-256, row count against the retained profile, nested metadata, URL set, prior report denial, retained robots receipt and request spacing. All five importable artifacts passed the credential-pattern screen. No redaction or quarantine was needed. Cross-source checks remain for the coordinator.
