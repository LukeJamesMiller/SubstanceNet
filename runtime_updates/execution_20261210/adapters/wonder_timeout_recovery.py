"""Offline D77 timeout resolution and scope-preserving monthly plan splits.

Call recovery only while holding the existing WONDER control lock. No helper
contacts CDC, changes an original, or treats an unfinished response as success.
"""
from __future__ import annotations

from collections import Counter
import copy
from datetime import datetime, timezone
import hashlib
import json
import re
import stat


MAXIMUM_QUERY_ATTEMPTS = 2
TRANSIENT_HTTP_STATUSES = {408, 429, 500, 502, 503, 504}
COOLDOWN_MARKER = "d77_timeout_cooldown"


class WonderTimeoutHold(RuntimeError):
    """The retained evidence does not authorize automatic timeout resolution."""


def _require(condition, detail):
    if not condition:
        raise WonderTimeoutHold(detail)


def _query(engine, job):
    return {field: job[field] for field in engine.QUERY_FIELDS}


def query_fingerprint(engine, job):
    """Identify query scope independently of plan state and adapter version."""
    return hashlib.sha256(json.dumps(_query(engine, job), sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def query_attempt_count(engine, control, job):
    """Count distinct durable attempts, including an unresolved active claim."""
    requested = _query(engine, job)
    resolved = control.data["resolved"]
    _require(isinstance(resolved, list), "WONDER resolution history is not a list")
    history = [*resolved, *([control.data["active"]] if control.data.get("active") else [])]
    attempts = set()
    for entry in history:
        _require(isinstance(entry, dict), "WONDER resolution history contains an invalid entry")
        previous = entry.get("job")
        if not isinstance(previous, dict) or previous.get("job_id") != requested["job_id"]:
            continue
        _require(all(field in previous for field in engine.QUERY_FIELDS),
                 "A previous attempt lacks the exact query needed to establish its retry limit")
        if _query(engine, previous) == requested:
            _require(isinstance(entry.get("attempt"), str) and bool(entry["attempt"]),
                     "A previous matching query lacks its attempt identity")
            attempts.add(entry["attempt"])
    return len(attempts)


def query_retry_allowed(engine, control, job, *, maximum_attempts=MAXIMUM_QUERY_ATTEMPTS):
    """Keep terminal query rejections and the attempt cap effective on restart."""
    _require(type(maximum_attempts) is int and 1 <= maximum_attempts <= MAXIMUM_QUERY_ATTEMPTS,
             "D77 timeout retries may authorize at most two attempts per exact query")
    if control.data.get("active") is not None or query_attempt_count(engine, control, job) >= maximum_attempts:
        return False
    requested = _query(engine, job)
    return not any(entry.get("job") == requested and entry.get("retry_allowed") is False
                   for entry in control.data["resolved"])


def _maximum_months(job):
    return 1 if job["outcome"] == "drug-and-alcohol" else 2


def _split_candidate(job):
    return (job["database"] == "D77" and job["state"] == "pending" and
            job["frequency"] == "monthly" and
            int(job["end"][-2:]) - int(job["start"][-2:]) + 1 > _maximum_months(job))


def _validate_controls(job, controls):
    """Check the public controls recorded by the existing pinned collector."""
    _require(isinstance(controls, dict), "Timeout receipt lacks its submitted query controls")
    database, year = job["database"], job["start"][:4]
    monthly = job["frequency"] == "monthly"
    date_name = "F_" + database + ".V1"
    date_control = controls.get(date_name)
    if monthly:
        months = range(int(job["start"][-2:]), int(job["end"][-2:]) + 1)
        _require(isinstance(date_control, list) and len(date_control) == len(months) and
                 all(isinstance(code, str) and re.fullmatch(fr"{year}[^0-9]?{month:02}", code)
                     for month, code in zip(months, date_control)),
                 "Timeout receipt month controls differ from the approved query")
    else:
        _require(date_control == year, "Timeout receipt year control differs from the approved query")
    underlying = database + (".V4" if job["outcome"] == "suicide" else ".V25")
    expected = {
        "B_1": database + ".V9-level2",
        "B_2": database + (".V1-level2" if monthly else ".V1-level1"),
        "B_3": database + ".V25-level1" if job["group_induced_parent"] else "*None*",
        date_name: date_control, "O_ucd": underlying, "O_export-format": "tsv",
        "O_show_zeros": True, "O_show_suppressed": True, "O_show_totals": False,
        "O_change_action-Send-Export Results": True,
    }
    if job["outcome"] == "suicide":
        expected["V_" + underlying] = "GR113-124"
    else:
        expected["F_" + underlying] = job["underlying"].split(",")
    if job["multiple_cause"]:
        expected.update({"O_mcd": database + ".V13",
                         "V_" + database + ".V13": "\n".join(job["multiple_cause"])})
    if not monthly:
        expected.update(M_31=True, M_32=True)
    _require(controls == expected and all(controls.get(key) is value for key, value in expected.items()
                                        if isinstance(value, bool)),
             "Timeout receipt query controls differ from the approved selections")


def _file_evidence(path):
    """Hash small receipt/error evidence without returning its private contents."""
    information = path.lstat()
    _require(stat.S_ISREG(information.st_mode), "Timeout evidence must be an ordinary file")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    after = path.lstat()
    _require((information.st_dev, information.st_ino, information.st_size, information.st_mtime_ns) ==
             (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns),
             "Timeout evidence changed while it was being checked")
    return dict(file_name=path.name, file_bytes=information.st_size, sha256=digest.hexdigest())


def _partial_artifacts(attempt):
    """Describe retained unfinished files; never hash, remove, or promote them."""
    _require(not list(attempt.rglob("*.tsv")),
             "A saved TSV requires original recovery before timeout resolution")
    paths = set(attempt.rglob("*.incoming"))
    downloads = attempt / "browser-downloads"
    if downloads.exists() or downloads.is_symlink():
        _require(stat.S_ISDIR(downloads.lstat().st_mode), "Browser download evidence directory is not ordinary")
        paths.update(downloads.rglob("*"))
    evidence = []
    for path in sorted(paths):
        information = path.lstat()
        _require(not stat.S_ISLNK(information.st_mode), "Unfinished browser evidence must not be a symbolic link")
        if stat.S_ISDIR(information.st_mode):
            continue
        _require(stat.S_ISREG(information.st_mode), "Unfinished browser evidence must be an ordinary file")
        evidence.append(dict(relative_path=path.relative_to(attempt).as_posix(),
                             file_bytes=information.st_size, modified_ns=information.st_mtime_ns,
                             device=information.st_dev, inode=information.st_ino))
    return evidence


def resolve_terminal_timeout(engine, control, manifest, terms, *,
                             maximum_attempts=MAXIMUM_QUERY_ATTEMPTS, allow_window_split=False):
    """Retire one proven terminal timeout while retaining every attempt artifact.

    HTTP 400 retires a rejected query without authorizing its resubmission.
    The explicit offline split may replace a wider pending monthly window.
    """
    _require(type(maximum_attempts) is int and 1 <= maximum_attempts <= MAXIMUM_QUERY_ATTEMPTS,
             "D77 timeout retries may authorize at most two attempts per exact query")
    active = control.data.get("active")
    if active is None:
        return None
    try:
        job = active["job"]
        matches = [item for item in manifest["jobs"] if item["job_id"] == job.get("job_id")]
        _require(len(matches) == 1 and job.get("database") == "D77",
                 "Active attempt is not an approved D77 query")
        approved = matches[0]
        _require(_query(engine, approved) == job and approved["state"] == "pending",
                 "Active query differs from the approved pending D77 plan")
        _require(job["job_id"] not in control.data["successes"],
                 "A staged success requires original recovery before timeout resolution")
        attempt = engine.get_attempt(active)
        receipt_path = attempt / "receipt.json"
        receipt = engine.read_json(receipt_path)
        _require(receipt.get("stage") == "submit query and download TSV" and
                 receipt.get("failure_type") == "TimeoutError",
                 "Only a recorded terminal submit-query TimeoutError can be resolved automatically")
        _require(not any(key in receipt for key in ("downloaded_utc", "file_name", "file_bytes", "sha256")),
                 "Recorded downloaded-original evidence requires original recovery first")
        _require(receipt.get("job") == job and receipt.get("attempt_id") == attempt.name and
                 receipt.get("address") == engine.ENTRY["D77"] and bool(terms.strip()) and
                 receipt.get("agreement_sha256") == hashlib.sha256(terms).hexdigest(),
                 "Timeout receipt query, attempt, address, or agreement does not match")
        _require(bool(re.fullmatch(r"[0-9a-f]{40}", receipt.get("collector_commit", ""))) and
                 isinstance(receipt.get("clicked_utc"), str),
                 "Timeout receipt lacks collection and agreement-acceptance provenance")
        engine.utc(receipt["clicked_utc"])
        _require(all(type(receipt.get(field)) is int and 200 <= receipt[field] < 300
                     for field in ("http_status", "agreement_reply_status")),
                 "Entry or agreement failure cannot be retried as a query timeout")
        _validate_controls(approved, receipt.get("controls"))
        _require(not receipt.get("dialog_type") and not (attempt / "submit-dialog.txt").exists(),
                 "An unexpected browser confirmation requires review before retry")
        _require(not any(receipt.get(key) for key in ("query_error", "explicit_query_error", "query_error_code")),
                 "An explicit query error cannot be retried as a transport timeout")
        status = receipt.get("query_http_status")
        _require(status is None or type(status) is int, "Timeout receipt has an invalid HTTP status")
        _require(status not in (401, 403), "CDC access denial must not be retried automatically")
        requires_split = status == 400 and allow_window_split and _split_candidate(approved)
        rejected = status == 400
        _require(rejected or status is None or (200 <= status < 300) or status in TRANSIENT_HTTP_STATUSES,
                 "The query returned a nontransient HTTP error; an eligible monthly window must be split before retry")
        partial = _partial_artifacts(attempt)
        evidence = {"receipt": _file_evidence(receipt_path)}
        error_path = attempt / "error.txt"
        if error_path.exists() or error_path.is_symlink():
            evidence["error"] = _file_evidence(error_path)
        count = query_attempt_count(engine, control, approved)
        _require(count > 0, "The active query is absent from its durable attempt history")

        # Reconstruct a missing publisher hold once. Control.throttle persists
        # this marker and deadline together before the claim is cleared.
        throttled = bool(receipt.get("throttled")) or status == 429
        if throttled:
            saved_deadline = receipt.get("cooldown_until_utc")
            if saved_deadline:
                deadline = engine.utc(saved_deadline)
                if deadline > engine.utc(control.data["next_start_utc"]):
                    control.extend(deadline)
            elif not active.get(COOLDOWN_MARKER):
                active[COOLDOWN_MARKER] = dict(recorded_utc=datetime.now(timezone.utc).isoformat(),
                                              attempt_id=attempt.name)
                control.throttle(None)
            else:
                _require(active[COOLDOWN_MARKER].get("attempt_id") == attempt.name,
                         "Saved timeout cooldown marker belongs to another attempt")
                recorded = engine.utc(active[COOLDOWN_MARKER]["recorded_utc"])
                _require(engine.utc(control.data["next_start_utc"]) >= recorded + engine.THROTTLE_WAIT,
                         "The persisted publisher throttle deadline was shortened")

        resolution = dict(copy.deepcopy(active), action="resolve-terminal-d77-timeout",
                          classification="query-rejected" if rejected else "submit-timeout",
                          reason=("Terminal HTTP 400 response; cause undetermined; unchanged query will not be retried"
                                  if rejected else "Terminal submit timeout; cause undetermined; retained response is not a validated original"),
                          resolved_utc=datetime.now(timezone.utc).isoformat(),
                          query_sha256=query_fingerprint(engine, approved), attempt_count=count,
                          maximum_attempts=maximum_attempts,
                          retry_allowed=count < maximum_attempts and not rejected,
                          requires_window_split=bool(requires_split), query_http_status=status,
                          partial_response_preserved=bool(partial), retained_partial_artifacts=partial,
                          evidence=evidence, publisher_request_made=False,
                          next_start_utc=control.data["next_start_utc"])
        _require(control.data["active"] == active, "Active attempt changed before timeout resolution")
        previous_resolved = list(control.data["resolved"])
        control.data["resolved"].append(resolution)
        control.data["active"] = None
        try:
            control.save()
        except Exception:
            control.data["resolved"] = previous_resolved
            control.data["active"] = active
            raise
        return resolution
    except WonderTimeoutHold:
        raise
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as error:
        raise WonderTimeoutHold("Timeout evidence is incomplete or inconsistent (" + type(error).__name__ +
                                "); active claim retained") from None


def split_pending_monthly_plan(engine, manifest, protected_job_ids=()):
    """Clone and split unsaved D77 windows without changing any observation."""
    revised = copy.deepcopy(manifest)
    protected = set(protected_job_ids)
    before, after = Counter(), Counter()
    identifiers = [job["job_id"] for job in manifest["jobs"]]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("The original WONDER plan contains duplicate job identifiers")
    for job in manifest["jobs"]:
        engine.count_months(before, job)
    jobs, splits = [], []
    for job in revised["jobs"]:
        if job["job_id"] in protected or not _split_candidate(job):
            jobs.append(job)
            continue
        if job.get("receipt"):
            raise ValueError("A pending WONDER query with a saved receipt must be reconciled before splitting")
        maximum = _maximum_months(job)
        first, last = int(job["start"][-2:]), int(job["end"][-2:])
        parent_query = _query(engine, job)
        provenance = dict(parent_query=parent_query, parent_query_sha256=query_fingerprint(engine, job),
                          maximum_months=maximum,
                          reason="Smaller approved D77 monthly windows following an observed multi-month timeout; cause undetermined")
        if "split_provenance" in job:
            provenance["previous_split_provenance"] = copy.deepcopy(job["split_provenance"])
        children = []
        for month in range(first, last + 1, maximum):
            child = copy.deepcopy(job)
            child.update(job_id=job["job_id"].rsplit("-", 1)[0] + f"-{month:02}",
                         start=job["start"][:5] + f"{month:02}",
                         end=job["start"][:5] + f"{min(last, month + maximum - 1):02}",
                         split_reason=provenance["reason"], split_provenance=copy.deepcopy(provenance))
            jobs.append(child)
            children.append(child["job_id"])
        splits.append(dict(parent_job_id=job["job_id"], parent_query_sha256=provenance["parent_query_sha256"],
                           maximum_months=maximum, child_job_ids=children))
    for job in jobs:
        engine.count_months(after, job)
    if before != after or len(jobs) != len({job["job_id"] for job in jobs}):
        raise ValueError("D77 splitting changed observation coverage or introduced duplicate identifiers")
    revised["jobs"] = jobs
    return revised, dict(changed=bool(splits), parents_split=len(splits), jobs_before=len(identifiers),
                         jobs_after=len(jobs), additional_jobs=len(jobs) - len(identifiers),
                         split_jobs=splits, protected_job_ids=sorted(protected))
