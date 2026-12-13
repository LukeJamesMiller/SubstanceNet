"""Merge census publication history without collecting unrelated working edits."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import tempfile
import uuid


STATUS_BEGIN = "<!-- substancenet-census:start -->"
STATUS_END = "<!-- substancenet-census:end -->"


def _reference_exists(publisher, reference):
    return publisher.git("rev-parse", "--quiet", "--verify", reference, check=False)[0] == 0


def _conflicting_paths(publisher):
    raw = publisher.git("diff", "--name-only", "--diff-filter=U", "-z", binary=True)
    return [item.decode("utf-8", errors="surrogateescape") for item in raw.split(b"\0") if item]


def _private_write(path, content):
    path.write_bytes(content)
    path.chmod(0o600)


def _status_outside(text, marker):
    begins, ends = text.count(STATUS_BEGIN), text.count(STATUS_END)
    if not begins and not ends:
        return text, None
    if begins != 1 or ends != 1:
        raise ValueError("STATUS.md contains ambiguous census section markers")
    start, end = text.index(STATUS_BEGIN), text.index(STATUS_END)
    if end < start:
        raise ValueError("STATUS.md census section markers are reversed")
    end += len(STATUS_END)
    return text[:start] + marker + text[end:], text[start:end]


def _insert_census_section(text, section):
    """Match the public writer's first insertion, including its separators."""
    heading, separator, tail = text.partition("\n")
    return (heading + "\n\n" + section + "\n\n" + tail if separator
            else text + "\n\n" + section + "\n")


def _resolve_status(publisher, snapshot):
    """Back up all versions; merge outside text and retain the local census block."""
    recovery = Path(publisher.state_directory) / "census" / "git-merge-recovery" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])
    recovery.mkdir(parents=True, mode=0o700)
    versions = {}
    for stage, name in ((1, "base"), (2, "local"), (3, "remote")):
        code, content, _ = publisher.git("show", f":{stage}:STATUS.md", check=False)
        versions[name] = content if code == 0 else None
        if code == 0:
            _private_write(recovery / (name + ".md"), content)
    status_path = Path(publisher.repository) / "STATUS.md"
    if status_path.is_symlink():
        raise ValueError("A STATUS.md symlink cannot be resolved as generated text")
    if status_path.is_file():
        _private_write(recovery / "conflicted-working.md", status_path.read_bytes())
    _private_write(recovery / "recovery.json", json.dumps({
        "snapshot": snapshot, "path": "STATUS.md",
        "local_commit": publisher.git("rev-parse", "HEAD"),
        "remote_commit": publisher.git("rev-parse", "MERGE_HEAD"),
        "available_stages": [name for name, content in versions.items() if content is not None],
    }, indent=2).encode())
    publisher.logger("census_merge_backup", message="Preserved STATUS.md merge versions before resolution.",
                     recovery_directory=str(recovery))
    # A deletion is substantive; only an optional missing add/add base is safe.
    if versions["local"] is None or versions["remote"] is None:
        raise ValueError("STATUS.md deletion conflicts require a reviewed resolution")
    marker = "<!-- substancenet-census:merge-slot-" + uuid.uuid4().hex + " -->"
    sections, texts, outside_texts = {}, {}, {}
    for name, content in versions.items():
        text = (content or b"").decode("utf-8")
        outside, sections[name] = _status_outside(text, marker)
        texts[name], outside_texts[name] = text, outside
        _private_write(recovery / (name + "-outside.md"), outside.encode())
    section = sections["local"] if sections["local"] is not None else sections["remote"]
    if section is None:
        raise ValueError("STATUS.md conflict is outside a generated census section")
    if (sections["base"] is None and sections["local"] is not None
            and texts["local"] == _insert_census_section(texts["base"], sections["local"])):
        # The local side changed only the exact generated insertion. Its extra
        # separators are not owner edits. Preserve the remote outside text
        # verbatim; no other local whitespace or content is normalized away.
        text = (outside_texts["remote"] if sections["remote"] is not None
                else _insert_census_section(texts["remote"], marker))
    else:
        code, merged, _ = publisher.git(
            "merge-file", "-p", str(recovery / "local-outside.md"),
            str(recovery / "base-outside.md"), str(recovery / "remote-outside.md"), check=False)
        if code != 0:
            raise ValueError("STATUS.md has conflicting edits outside the generated census section")
        text = merged.decode("utf-8")
    if text.count(marker) != 1:
        raise ValueError("The merged STATUS.md does not retain one unambiguous census section")
    resolved = text.replace(marker, section).encode()
    descriptor, temporary_name = tempfile.mkstemp(prefix=".census-status-merge-", dir=status_path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(resolved)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.chmod(status_path.stat().st_mode & 0o777 if status_path.exists() else 0o644)
        temporary.replace(status_path)
    finally:
        temporary.unlink(missing_ok=True)
    publisher.git("add", "--", "STATUS.md")
    return str(recovery)


def _scan_merge_objects(publisher):
    # The index was empty before merging. These entries belong to the ordinary
    # merge; unstaged local files are not added to it.
    for row in publisher.git("diff", "--cached", "--raw", "--no-abbrev").splitlines():
        fields = row.split()
        if len(fields) >= 4 and fields[3] != "0" * 40:
            publisher.scan_object(fields[3])


def _resolve_questions(publisher):
    """Merge owner text and answers while regenerating only the managed queue."""
    from substancenet_census_controls import QUESTION_BEGIN, QUESTION_END
    controls = getattr(publisher, "owner_controls", None)
    if controls is None:
        raise RuntimeError("The live question manager is unavailable for this merge.")
    recovery = Path(publisher.state_directory) / "census/git-merge-recovery" / ("questions-" + uuid.uuid4().hex)
    recovery.mkdir(parents=True, mode=0o700)
    versions, outside, sections = {}, {}, {}
    for stage, label in ((1, "base"), (2, "local"), (3, "remote")):
        code, content, _ = publisher.git("show", f":{stage}:QUESTIONS.md", check=False)
        if code and label != "base":
            raise RuntimeError("A question-file deletion requires owner direction; all versions were retained.")
        text = (content if code == 0 else b"").decode("utf-8")
        versions[label] = text
        _private_write(recovery / (label + ".md"), text.encode())
        if text.count(QUESTION_BEGIN) != text.count(QUESTION_END) or text.count(QUESTION_BEGIN) > 1:
            raise ValueError("Ambiguous live question markers; originals retained for review.")
        if QUESTION_BEGIN in text:
            before, tail = text.split(QUESTION_BEGIN, 1)
            section, after = tail.split(QUESTION_END, 1)
            sections[label] = QUESTION_BEGIN + section + QUESTION_END
            text = before.rstrip() + after
        else:
            sections[label] = ""
        text = re.sub(r"\*\*(?:No|\d+) open questions?\.\*\*(?: See Live census questions below\.)?",
                      "**No open questions.**", text, count=1)
        text = re.sub(r"(next new question number is \*\*)Q-\d+(\*\*)", r"\g<1>Q-045\2", text, flags=re.I)
        outside[label] = text.rstrip() + "\n"
        _private_write(recovery / (label + "-outside.md"), outside[label].encode())
    code, merged, _ = publisher.git("merge-file", "-p", str(recovery / "local-outside.md"),
                                   str(recovery / "base-outside.md"), str(recovery / "remote-outside.md"), check=False)
    if code:
        raise RuntimeError("QUESTIONS.md has competing owner text outside the managed section; originals retained in " + str(recovery))
    controls.poll(fetch=False)
    combined = merged.decode("utf-8").rstrip() + "\n\n" + (sections["remote"] or sections["local"])
    resolved = controls.render_questions(combined).encode()
    path = Path(publisher.repository) / "QUESTIONS.md"
    if path.is_symlink():
        raise ValueError("QUESTIONS.md must be an ordinary file.")
    _private_write(path, resolved)
    publisher.authorize_generated_document("QUESTIONS.md", resolved)
    publisher.git("add", "--", "QUESTIONS.md")
    publisher.logger("census_questions_merged", message="Retained owner answers, settled rulings and current questions across concurrent edits.",
                     recovery_directory=str(recovery))
    return str(recovery)


def synchronize_census_repository(publisher, snapshot):
    """Synchronize main while preserving unrelated unstaged/untracked files.

    Existing staged or unresolved work is never adopted. No dirty files are
    checkpointed here, and no stash, reset, rebase, force push or push is used.
    """
    if publisher.git("branch", "--show-current") != "main":
        raise RuntimeError("Run the census against the existing main checkout.")
    if publisher.git("ls-files", "--unmerged", "-z", binary=True):
        raise RuntimeError("The Git index has unresolved work. It was preserved; finish that resolution before resuming the census.")
    if publisher.git("diff", "--cached", "--name-only", "-z", binary=True):
        raise RuntimeError("The Git index contains staged work. It was preserved; the census did not commit or unstage it.")
    for reference in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD"):
        if _reference_exists(publisher, reference):
            raise RuntimeError("An existing Git operation is unfinished (" + reference + "). Its state was preserved.")

    publisher.git("fetch", "origin", "main")
    current = publisher.git("rev-parse", "HEAD")
    remote = publisher.git("rev-parse", "origin/main")
    result = {"state": "synchronized", "previous_commit": current, "remote_commit": remote,
              "strategy": "unchanged", "snapshot": snapshot}
    if current == remote or publisher.git("merge-base", "--is-ancestor", remote, current, check=False)[0] == 0:
        result["strategy"] = "unchanged" if current == remote else "local_ahead"
        publisher.refresh_controls()
        result["current_commit"] = current
        return result

    local_is_ancestor = publisher.git("merge-base", "--is-ancestor", current, remote, check=False)[0] == 0
    arguments = (("merge", "--ff-only", "--no-autostash", "origin/main") if local_is_ancestor else
                 ("merge", "--no-commit", "--no-edit", "--no-autostash", "origin/main"))
    try:
        code, _, stderr = publisher.git(*arguments, check=False)
        if code:
            conflicts = _conflicting_paths(publisher)
            if conflicts and set(conflicts).issubset({"STATUS.md", "QUESTIONS.md"}) and _reference_exists(publisher, "MERGE_HEAD"):
                if "STATUS.md" in conflicts:
                    result["recovery_directory"] = _resolve_status(publisher, snapshot)
                if "QUESTIONS.md" in conflicts:
                    result["questions_recovery_directory"] = _resolve_questions(publisher)
            else:
                detail = ", ".join(conflicts) if conflicts else stderr.decode(errors="replace").strip()[-2000:]
                raise RuntimeError("Census merge could not preserve local work automatically: " + detail)
        remaining = _conflicting_paths(publisher)
        if remaining:
            raise RuntimeError("Census merge has unresolved paths: " + ", ".join(remaining))
        publisher.refresh_controls()
        if _reference_exists(publisher, "MERGE_HEAD"):
            _scan_merge_objects(publisher)
            publisher.git("commit", "--no-edit")
        result["strategy"] = "fast_forward" if local_is_ancestor else "merge"
        result["current_commit"] = publisher.git("rev-parse", "HEAD")
        publisher.logger("census_repository_synchronized", message="Merged repository history; unrelated working files were not staged.",
                         strategy=result["strategy"], commit=result["current_commit"],
                         recovery_directory=result.get("recovery_directory"))
        return result
    except Exception as error:
        if _reference_exists(publisher, "MERGE_HEAD"):
            code, _, stderr = publisher.git("merge", "--abort", check=False)
            if code:
                raise RuntimeError(str(error) + "; ordinary merge abort also failed. No reset was attempted; inspect the retained index and working tree. "
                                   + stderr.decode(errors="replace").strip()[-1000:]) from error
        raise
