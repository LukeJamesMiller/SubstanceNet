"""One parent-admitted, independently resumable representation measurement group."""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import tempfile
import time
import uuid

import substancenet_census_measurements as measurements


def _task_context():
    try:
        from substancenet_census_process import task_context
        return task_context()
    except (ImportError, AttributeError):
        return {}


def _admission_classification(admission):
    admission = admission or {}
    return {key: admission[key] for key in ("reason_class", "limit", "retry_after_active_work") if key in admission}


def _result(job, receipt, budget=None, **extra):
    return {"state": receipt.get("state", "pending"), "work_id": job["work_id"],
            "group_id": job["group"]["group_id"], "row": job["group"]["row"],
            "receipt_path": job["receipt_path"], "result_path": job["receipt_path"],
            "input_signature": job["input_signature"], "plan_fingerprint": job["group"]["plan_fingerprint"],
            "attempted": bool(receipt.get("attempted")), "complete": bool(receipt.get("complete")),
            "reason": receipt.get("reason"), "pending": receipt.get("pending"),
            "repairable": receipt.get("state") == "failed", "output_paths": [],
            "completion_details": {"saved_measurements": len(receipt.get("measurements", [])) if "measurements" in receipt else receipt.get("saved_measurements", 0),
                                   "prediction_records": receipt.get("prediction_records", 0), "attempts": receipt.get("attempts", 0)},
            "budget": budget, **_admission_classification(receipt.get("pending")), **extra}


def _fixed_width_basis(table):
    locator = table['locator']
    if locator['format'] != 'txt':
        return None
    if table['row'] == 37 and not locator.get('container') and Path(locator['path']).name == 'est25all.txt':
        return 'SAIPE fixed-width native text has no delimited header'
    if (table['row'] == 46 and locator.get('container') == 'zip'
            and locator.get('json_container', '').partition('#')[2] in
            {'agency_header', 'monthly_header', 'monthly_header_extended'}):
        return 'FBI ASR fixed-width record subtype shares a physical archive member; it is not a delimited table'
    return None


def run_group_job(job_path, emit=None, cancelled=None, *, run_probe=None, now=None):
    """Run only this group; no source/synthesis catalog or worker pool is loaded."""
    from substancenet_census_analysis import _atomic_json, _now, _run_probe
    run_probe, now = run_probe or _run_probe, now or _now
    job = measurements._read_job_json(job_path)
    if job.get("version") != measurements.JOB_VERSION:
        raise ValueError("Unsupported measurement job version")
    group, path = job["group"], Path(job["receipt_path"])
    status = measurements._read_group_status(path)
    if status.get("plan_fingerprint") == group["plan_fingerprint"] and measurements._completed_group_outputs_current(status):
        return _result(job, status, reused_completed=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = Path(str(path) + ".lock").open("a+b")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        return _result(job, {"state": "blocked", "reason": "This measurement group already has an active worker",
                            "pending": {"reason_class": "active_group", "retry_after_active_work": True}})
    ledger = measurements.MeasurementLedger(job["ledger_path"], job["budget_epoch"])
    lease = job["work_id"] + ":" + uuid.uuid4().hex
    claimed = False
    receipt = measurements._read_job_json(path)
    context = _task_context()
    revision = context.get("binding_revision") or context.get("revision") or measurements._identity("measurement-code", [Path(__file__).read_text(), Path(measurements.__file__).read_text()])
    initial_budget = ledger.snapshot()
    configuration_revision = initial_budget["configuration_revision"]
    same_attempt_basis = (receipt.get("binding_revision") == revision
                          and receipt.get("budget_configuration_revision") == configuration_revision
                          and receipt.get("budget_epoch") == job["budget_epoch"])

    def save():
        nonlocal receipt
        receipt["updated_utc"] = now()
        receipt = measurements._write_group_receipt(path, receipt)

    def progress(message, **details):
        if emit:
            emit(message, group_id=group["group_id"], row=group["row"], stage="E", operation="representation measurement",
                 artifact=group["tables"][0]["source_path"], **details)

    def stop_if_requested():
        if cancelled and cancelled():
            raise InterruptedError("Measurement group interrupted; successful samples are retained")

    try:
        if receipt.get("plan_fingerprint") != group["plan_fingerprint"]:
            receipt = {"version": measurements.JOB_VERSION, "work_id": job["work_id"], "group_id": group["group_id"], "row": group["row"],
                       "plan_fingerprint": group["plan_fingerprint"], "measurements": [], "attempts": 0}
        if measurements._completed_group_outputs_current(receipt):
            return _result(job, receipt, initial_budget, reused_completed=True)
        if receipt.get("complete"):
            receipt.update(state="pending", complete=False, reason="Saved predictions are unavailable; successful samples remain reusable")
        if receipt.get("state") == "failed" and same_attempt_basis:
            return _result(job, receipt, initial_budget, reused_failure=True)
        previous_attempts = int(receipt.get("attempts", 0))
        # Same-failure/same-binding replays returned above. Every remaining
        # admission is finite planned work, a changed-basis retry, or recovery;
        # an automatic plan allowance must not become a lifetime retry ceiling.
        allow_extension = True
        receipt.update(state="running", complete=False, pid=os.getpid(), process_identity=measurements._process_identity(os.getpid()),
                       binding_revision=revision, budget_configuration_revision=configuration_revision, budget_epoch=job["budget_epoch"],
                       attempts=previous_attempts + 1, reason=None, pending=None,
                       last_attempt={"started_utc": now(), "samples_attempted": 0, "samples_measured": 0, "input_bytes_used": 0})
        save()
        progress("Started independent representation measurement group", event={"kind": "started", "work_id": job["work_id"], "stage": "E", "receipt_path": str(path)})
        stop_if_requested()
        bases = [_fixed_width_basis(table) for table in group["tables"]]
        if bases and all(bases):
            receipt.update(state="completed", complete=True, reason=None, pending=None, next_pass=None,
                           predictions=({**measurements._prediction(table, []), "basis": basis,
                                         "next_action": "Retain the native artifact; alternate encoding size remains unknown"}
                                        for table, basis in zip(group["tables"], bases)))
            save()
            progress("Native representation retained; alternate encoding was not measured",
                     event={"kind": "completed", "work_id": job["work_id"], "evidence": [str(path)]})
            return _result(job, receipt, ledger.snapshot())
        pass_name = measurements._next_group_pass(group, receipt)
        if pass_name is not None:
            admission = ledger.claim_disk(lease, job["work_id"], job["temporary_directory"], int(job["configuration"]["temporary_peak_bytes"]))
            if not admission["granted"]:
                receipt.update(state="blocked", reason=admission["reason"], pending=admission)
                save()
                progress(receipt["reason"], event={"kind": "blocked", "work_id": job["work_id"], "reason": receipt["reason"],
                         "evidence": [str(path)], "pending": admission, **_admission_classification(admission)})
                return _result(job, receipt, ledger.snapshot(), retry_after_active_work=admission.get("retry_after_active_work", False))
            claimed = True
        while pass_name is not None:
            stop_if_requested()
            primary = group["tables"][0]
            table = primary if pass_name == "primary" or receipt.get("primary_failure") else group["tables"][-1]
            max_bytes = int(group["primary_bytes"] if pass_name == "primary" else group["refinement_bytes"])
            max_records = int(group["primary_records"] if pass_name == "primary" else group["refinement_records"])
            seconds = 120 if pass_name == "primary" else 480
            if type(table.get("decoded_size_bytes")) is int:
                max_bytes = min(max_bytes, table["decoded_size_bytes"] + 1)
            admission = ledger.reserve_sample(lease, max_bytes, seconds, allow_extension)
            if not admission["granted"]:
                receipt.update(state="blocked", reason=admission["reason"], pending=admission, next_pass=pass_name)
                save()
                progress(receipt["reason"], event={"kind": "blocked", "work_id": job["work_id"], "reason": receipt["reason"],
                         "evidence": [str(path)], "pending": admission, **_admission_classification(admission)})
                return _result(job, receipt, ledger.snapshot(), retry_after_active_work=admission.get("retry_after_active_work", False))
            receipt["attempted"] = True
            receipt["last_attempt"]["samples_attempted"] += 1
            receipt["next_pass"] = pass_name
            save()
            progress(f"Measuring {pass_name} representation sample", event={"kind": "sample_started", "work_id": job["work_id"], "pass": pass_name})
            result = None
            try:
                with tempfile.TemporaryDirectory(prefix="census-group-probe-", dir=job["temporary_directory"]) as directory:
                    request = {**table["locator"], "directory": directory, "runtime_directory": str(Path(measurements.__file__).parent),
                        "max_bytes": max_bytes, "max_records": max_records,
                        "field_names": group.get("schema_fields", {}).get(table.get("schema_id"), group["field_names"]),
                        "encoding": table.get("sampling", {}).get("encoding") or "utf-8-sig", "delimiter": table.get("sampling", {}).get("delimiter")}
                    request_path = Path(directory) / "request.json"
                    _atomic_json(request_path, request, public=False)
                    result = run_probe([job["configuration"]["python"], "-c", measurements.PROBE_PROGRAM, str(request_path)], cancelled, admission["deadline"])
                if int(result["sample_input_bytes"]) > max_bytes:
                    raise ValueError("Measurement reader exceeded its declared input-byte sample allowance")
                if (result.get("complete_input") and type(table.get("row_count")) is int
                        and table.get("row_count_evidence") in {"Recorded", "Measured"}
                        and result["sample_rows"] != table["row_count"]):
                    raise ValueError("Complete measurement disagrees with recorded native row count")
                sample = {"measurement_id": measurements._identity("measurement", [table["input_fingerprint"], pass_name, max_bytes, max_records]),
                    "group_id": group["group_id"], "status": "measured", "pass": pass_name, "row": table["row"], "asset_id": table["asset_id"],
                    "table_id": table["table_id"], "source_path": table["source_path"], "input_fingerprint": table["input_fingerprint"],
                    "measurement_date": now(), "native_row_count": table.get("row_count"), "native_row_count_evidence": table.get("row_count_evidence"),
                    "evidence_label": "Measured", "group_applicability": group.get("applicability"),
                    "information_preservation": "Native sampled cell spellings or JSON presence/value states retained; originals remain retained", **result}
                receipt.setdefault("measurements", []).append(sample)
                ledger.settle_sample(lease, result["sample_input_bytes"], measured=True)
                receipt["last_attempt"]["samples_measured"] += 1
                receipt["last_attempt"]["input_bytes_used"] += int(result["sample_input_bytes"])
                save()  # The sample is durable before refinement or progress.
                progress("Representation sample committed", event={"kind": "sample_completed", "work_id": job["work_id"], "pass": pass_name, "evidence": [str(path)]})
            except (InterruptedError, MemoryError):
                raise
            except Exception as error:
                if "failed to map segment from shared object" in str(error).lower():
                    raise MemoryError("Measurement interpreter could not map its native libraries within the assigned address-space allowance") from error
                known_read = int(result["sample_input_bytes"]) if isinstance(result, dict) and type(result.get("sample_input_bytes")) is int else None
                ledger.settle_sample(lease, known_read, measured=False)
                receipt["last_attempt"]["input_bytes_used"] += max_bytes if known_read is None else known_read
                if pass_name == "primary" and "No complete native record fits" in str(error):
                    receipt["primary_failure"] = str(error)
                    receipt["next_pass"] = "refinement"
                    save()
                    progress("Primary sample needs its declared larger refinement", event={"kind": "refinement", "work_id": job["work_id"], "reason": str(error), "evidence": [str(path)]})
                else:
                    reason = f"{type(error).__name__}: {error}"
                    receipt.update(state="failed", complete=False, reason=reason,
                        pending={"kind": "execution", "reason": reason, "table_id": table["table_id"], "source_path": table["source_path"],
                                 "next_action": "Apply a checked correction and retry this group; successful group/sample receipts remain retained"})
                    save()
                    diagnostic = {"kind": "failure", "work_id": job["work_id"], "group_id": group["group_id"], "row": group["row"], "stage": "E",
                        "operation": "representation measurement", "message": reason, "reason": reason, "input_signature": job["input_signature"],
                        "binding_revision": revision, "evidence": [str(path), str(job_path)], "source_path": table["source_path"]}
                    progress("Representation group failed; independent groups may continue", event=diagnostic)
                    return _result(job, receipt, ledger.snapshot())
            pass_name = measurements._next_group_pass(group, receipt)
        stop_if_requested()
        receipt.update(state="completed", complete=True, reason=None, pending=None, next_pass=None,
                       predictions=(measurements._prediction(table, receipt.get("measurements", [])) for table in group["tables"]))
        save()
        progress("Representation group completed and committed", event={"kind": "completed", "work_id": job["work_id"], "evidence": [str(path)]})
        return _result(job, receipt, ledger.snapshot())
    except (InterruptedError, MemoryError) as error:
        receipt.update(state="pending", complete=False, reason=str(error), interrupted=True)
        save()
        raise
    except Exception as error:
        reason = f"{type(error).__name__}: {error}"
        receipt.update(state="failed", complete=False, reason=reason,
                       pending={"kind": "execution", "reason": reason, "next_action": "Repair this group's durable measurement operation and resume"})
        save()
        progress("Representation group failed; independent groups may continue", event={
            "kind": "failure", "work_id": job["work_id"], "group_id": group["group_id"], "row": group["row"], "stage": "E",
            "operation": "representation measurement", "message": reason, "reason": reason, "input_signature": job["input_signature"],
            "binding_revision": revision, "evidence": [str(path), str(job_path)]})
        return _result(job, receipt, ledger.snapshot())
    finally:
        if claimed:
            ledger.release(lease)
        ledger.close()
        lock.close()
