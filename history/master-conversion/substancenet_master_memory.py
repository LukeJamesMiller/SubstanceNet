"""Deterministic context compaction for the master supervisor.

Keep binding instructions and explicit working memory intact. Retain recent
complete Responses API tool exchanges, including their reasoning items. A
coordinator persistence callback can retain an oversized exchange exactly and
replace its bulky results with references. If reasoning or arguments cannot
fit, replace the whole completed exchange with one reference notice; never
truncate a call or reasoning item, or leave an orphan tool result.
"""
from copy import deepcopy
import json
import re


CONTEXT_PREFIX = "SubstanceNet master working memory (current snapshot):\n"
OWNER_UPDATE_PREFIX = "Updated owner instructions:\n"
OMITTED_LOG_PREFIX = (
    "[Earlier tool log omitted by local context compaction; "
    "the complete result remains in the durable tool journal.]\n"
)
ARCHIVED_EXCHANGE_PREFIX = "SubstanceNet retained exchange (already recorded work):\n"
ARCHIVED_OUTPUT_MARKER = "retained_exchange_output"
_ARCHIVE_NOTICE = (
    "Prior calls and their recorded results are retained exactly at this reference. "
    "Read the saved evidence with read_work_result when omitted details matter; "
    "do not rerun operations to reconstruct context. A recorded result does not imply success."
)


class CompactionBudgetError(ValueError):
    """Required context cannot fit, or durable overflow recovery is unavailable."""


class CompactionHistoryError(ValueError):
    """Tool history is incomplete and cannot be safely replayed to the API."""


def encoded_message_bytes(messages):
    """Match the existing supervisor's json.dumps(...).encode() accounting."""
    return len(json.dumps(messages).encode("utf-8"))


def _content_text(message):
    content = message.get("content")
    return content if message.get("role") == "user" and isinstance(content, str) else ""


def _is_old_context(message):
    text = _content_text(message)
    return text.startswith(CONTEXT_PREFIX) or (
        text.startswith("Earlier tool history remains in ")
        and ". Durable current task progress:\n" in text
    )


def _complete_exchanges(history):
    """Group a response and all its tool results without splitting reasoning."""
    exchanges, current = [], []
    pending, calls_seen = set(), set()
    for item in history:
        kind = item.get("type")
        if kind == "function_call":
            call_id = item.get("call_id")
            if not isinstance(call_id, str) or not call_id or call_id in calls_seen:
                raise CompactionHistoryError("Missing or duplicate function call identity")
            calls_seen.add(call_id)
            pending.add(call_id)
            current.append(item)
        elif kind == "function_call_output":
            call_id = item.get("call_id")
            if call_id not in pending:
                raise CompactionHistoryError(
                    "Orphan tool result; restore its call from the durable journal before requesting the API"
                )
            current.append(item)
            pending.remove(call_id)
            if not pending:
                exchanges.append(current)
                current = []
        else:
            if item.get("role") in {"user", "system", "developer"} and current and not pending:
                exchanges.append(current)
                current = []
            current.append(item)
    if pending:
        raise CompactionHistoryError(
            "Incomplete tool exchange; finish or reconcile pending calls before compacting"
        )
    if current:
        exchanges.append(current)
    return exchanges


def _shorten_text(text, tail_characters):
    if len(text) <= tail_characters:
        return text
    tail = text[-tail_characters:] if tail_characters else ""
    shortened = OMITTED_LOG_PREFIX + tail
    # Never inflate a short result just to attach an omission notice.
    if len(json.dumps(shortened).encode("utf-8")) >= len(json.dumps(text).encode("utf-8")):
        return text
    return shortened


def _shorten_logs(exchanges, tail_characters, text_tool_names):
    calls = {item["call_id"]: item.get("name") for block in exchanges for item in block
             if item.get("type") == "function_call"}
    result = []
    for block in exchanges:
        shortened = []
        for item in block:
            if (item.get("type") != "function_call_output"
                    or calls.get(item.get("call_id")) not in text_tool_names
                    or not isinstance(item.get("output"), str)):
                shortened.append(item)
                continue
            original = item["output"]
            try:
                parsed = json.loads(original)
            except (ValueError, TypeError):
                output = _shorten_text(original, tail_characters)
            else:
                # Preserve exit_code, state, receipts, paths, and every other
                # field. Only the supervisor's text log fields can be clipped.
                if not isinstance(parsed, dict):
                    shortened.append(item)
                    continue
                changed = False
                for key in ("output", "stdout", "stderr"):
                    value = parsed.get(key)
                    if isinstance(value, str) and len(value) > tail_characters:
                        parsed[key] = _shorten_text(value, tail_characters)
                        changed = True
                output = json.dumps(parsed, ensure_ascii=False) if changed else original
            shortened.append(dict(item, output=output))
        result.append(shortened)
    return result


def _flatten(exchanges):
    return [item for block in exchanges for item in block]


def _fit_exchanges(protected, exchanges, max_bytes, text_tool_names):
    full = protected + _flatten(exchanges)
    if encoded_message_bytes(full) <= max_bytes:
        return exchanges
    minimum = _shorten_logs(exchanges, 0, text_tool_names)
    if encoded_message_bytes(protected + _flatten(minimum)) > max_bytes:
        return None
    # Find the longest common tail allowance fitting the real JSON byte budget.
    # A character allowance avoids cutting UTF-8 sequences; the byte check also
    # accounts for JSON escaping and non-ASCII text.
    high = max((len(item.get("output", "")) for block in exchanges for item in block
                if item.get("type") == "function_call_output"
                and isinstance(item.get("output"), str)), default=0)
    low, best = 0, minimum
    while low <= high:
        middle = (low + high) // 2
        candidate = _shorten_logs(exchanges, middle, text_tool_names)
        if encoded_message_bytes(protected + _flatten(candidate)) <= max_bytes:
            best, low = candidate, middle + 1
        else:
            high = middle - 1
    return best


def _persisted_reference(exchange, persist_exchange):
    """Require durable success before replacing anything in the API history."""
    try:
        receipt = persist_exchange(deepcopy(exchange))
    except Exception as error:
        raise CompactionBudgetError(
            "Could not persist the oversized exchange; original history was preserved. "
            "No API request was made."
        ) from error
    if (not isinstance(receipt, dict) or not isinstance(receipt.get("reference"), str)
            or not receipt["reference"].strip()
            or not isinstance(receipt.get("sha256"), str)
            or not re.fullmatch(r"[0-9a-fA-F]{64}", receipt["sha256"])
            or type(receipt.get("size_bytes")) is not int or receipt["size_bytes"] <= 0):
        raise CompactionBudgetError(
            "Oversized-exchange persistence did not return a durable reference, SHA-256 and byte size; "
            "original history was preserved. No API request was made."
        )
    return {name: receipt[name] for name in ("reference", "sha256", "size_bytes")}


def _result_metadata(output):
    if isinstance(output, str):
        try:
            output = json.loads(output)
        except (TypeError, ValueError):
            return {}
    if not isinstance(output, dict):
        return {}
    metadata = {}
    for name in ("state", "status", "exit_code", "returncode"):
        if name not in output:
            continue
        value = output[name]
        if (isinstance(value, (str, int, bool, type(None)))
                and len(json.dumps(value).encode("utf-8")) <= 256):
            metadata[name] = value
    return metadata


def _excerpt(text, characters):
    if not characters:
        return ""
    if len(text) <= characters:
        return text
    head = (characters + 1) // 2
    tail = characters // 2
    return text[:head] + "\n[Middle omitted; exact content is retained.]\n" + (text[-tail:] if tail else "")


def _referenced_outputs(exchange, receipt, excerpt_characters):
    """Keep exact call/reasoning items and substitute only archived output values."""
    referenced = []
    for index, item in enumerate(exchange):
        if item.get("type") != "function_call_output":
            referenced.append(item)
            continue
        original = item.get("output")
        summary = {"context_compaction": ARCHIVED_OUTPUT_MARKER, "saved_exchange": receipt,
                   "item_index": index, "result_metadata": _result_metadata(original),
                   "note": "Exact prior result retained; read the reference instead of rerunning the call."}
        if excerpt_characters and isinstance(original, str):
            summary["incomplete_excerpt"] = _excerpt(original, excerpt_characters)
        replacement = dict(item, output=json.dumps(summary, ensure_ascii=False))
        # Keep already small results verbatim, including their result status.
        referenced.append(replacement if encoded_message_bytes([replacement]) < encoded_message_bytes([item]) else item)
    return referenced


def _fit_output_references(protected, exchange, receipt, max_bytes):
    minimum = _referenced_outputs(exchange, receipt, 0)
    if encoded_message_bytes(protected + minimum) > max_bytes:
        return None
    low, best = 0, minimum
    high = max((len(item["output"]) for item in exchange
                if item.get("type") == "function_call_output" and isinstance(item.get("output"), str)), default=0)
    while low <= high:
        middle = (low + high) // 2
        candidate = _referenced_outputs(exchange, receipt, middle)
        if encoded_message_bytes(protected + candidate) <= max_bytes:
            best, low = candidate, middle + 1
        else:
            high = middle - 1
    return best


def _recorded_calls(exchange):
    results = {item.get("call_id"): (index, item) for index, item in enumerate(exchange)
               if item.get("type") == "function_call_output"}
    summaries = []
    for item in exchange:
        if item.get("type") != "function_call":
            continue
        index, output = results[item["call_id"]]
        summaries.append({"call_id": item["call_id"], "tool_name": item.get("name"),
                          "result_item_index": index, "result_metadata": _result_metadata(output.get("output"))})
    return summaries


def _latest_readable_result(exchange):
    for item in reversed(exchange):
        if item.get("type") == "function_call_output" and isinstance(item.get("output"), str):
            return item["output"]
        if item.get("role") in {"assistant", "user"} and isinstance(item.get("content"), str):
            return item["content"]
    return ""


def _reference_notice(protected, exchange, receipt, max_bytes):
    """Replace an indivisible exchange coherently, without synthetic tool calls."""
    def message(document):
        return {"role": "user", "content": ARCHIVED_EXCHANGE_PREFIX + json.dumps(document, ensure_ascii=False)}

    def fits(document):
        return encoded_message_bytes(protected + [message(document)]) <= max_bytes

    document = {"saved_exchange": receipt, "note": _ARCHIVE_NOTICE}
    if not fits(document):
        raise CompactionBudgetError(
            "The oversized exchange was retained, but its durable reference cannot fit with the binding "
            "instructions and current work memory. Reduce redundant referenced memory detail; "
            "instructions were not dropped and no API request was made."
        )
    calls = _recorded_calls(exchange)
    candidate = {**document, "recorded_call_count": len(calls), "calls": [], "omitted_call_count": len(calls)}
    if fits(candidate):
        document = candidate
        # Retain exact recent identifiers/status values, never clipped IDs or
        # invented outcomes. Any omitted entries remain in the exact artifact.
        for summary in reversed(calls):
            candidate = {**document, "calls": [summary, *document["calls"]],
                         "omitted_call_count": document["omitted_call_count"] - 1}
            if fits(candidate):
                document = candidate
    source = _latest_readable_result(exchange)
    low, high, best = 1, len(source), document
    while low <= high:
        middle = (low + high) // 2
        candidate = {**document, "incomplete_excerpt": _excerpt(source, middle)}
        if fits(candidate):
            best, low = candidate, middle + 1
        else:
            high = middle - 1
    return [message(best)]


def _recover_oversized_exchange(protected, exchange, max_bytes, persist_exchange):
    receipt = _persisted_reference(exchange, persist_exchange)
    referenced = _fit_output_references(protected, exchange, receipt, max_bytes)
    if referenced is not None:
        return referenced
    return _reference_notice(protected, exchange, receipt, max_bytes)


def compact_master_messages(base_messages, messages, context, max_bytes, *,
                            recent_exchange_count=8, text_tool_names=("run_shell",),
                            persist_exchange=None):
    """Return a bounded, API-valid history with fresh explicit working memory.

    ``messages`` must start with ``base_messages``. ``context`` is the complete
    current durable snapshot supplied by the coordinator, including its plan,
    completed actions, decisions, evidence paths, and next action. It is never
    clipped. Current owner-update messages are complete control snapshots in
    this runtime, so retain the newest one and discard superseded snapshots.

    Prefer the latest eight complete exchanges and retain more when they fit.
    On overflow, shorten text-tool logs before dropping older exchanges. Keep
    all reasoning and arguments belonging to retained calls. Unknown tool and
    multimodal results stay opaque unless retained through the persistence
    callback. Inputs are not mutated. Repeated calls
    replace the one context snapshot rather than accumulating summaries.

    ``persist_exchange`` receives an exact copied list of the newest complete
    exchange and must persist it durably before returning a mapping containing
    ``reference``, ``sha256`` and ``size_bytes``. On otherwise indivisible
    overflow, prefer archived output references with exact call/reasoning
    items. If those items still cannot fit, replace the entire completed
    exchange with one ordinary reference notice. The callback is not invoked
    for normal compaction. Its failure never changes the supplied history.

    Protected instructions/context and a durable recovery reference must fit.
    Without a persistence callback, indivisible overflow remains a local error.
    Never silently discard instructions or replay an archived operation.
    """
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if type(recent_exchange_count) is not int or recent_exchange_count <= 0:
        raise ValueError("recent_exchange_count must be a positive integer")
    if list(messages[:len(base_messages)]) != list(base_messages):
        raise CompactionHistoryError("History does not begin with the current binding base messages")
    if any(not isinstance(item, dict) for item in messages):
        raise CompactionHistoryError("Expected dictionary API messages")
    history, latest_owner_update, additional_binding = [], None, []
    for item in messages[len(base_messages):]:
        if _is_old_context(item):
            continue
        if _content_text(item).startswith(OWNER_UPDATE_PREFIX):
            latest_owner_update = item
        elif item.get("role") in {"system", "developer"}:
            additional_binding.append(item)
        else:
            history.append(item)
    protected = list(base_messages)
    protected.extend(additional_binding)
    if latest_owner_update is not None:
        protected.append(latest_owner_update)
    protected.append({"role": "user", "content": CONTEXT_PREFIX + json.dumps(context, ensure_ascii=False)})
    protected_bytes = encoded_message_bytes(protected)
    if protected_bytes > max_bytes:
        raise CompactionBudgetError(
            f"Binding instructions and current work memory require {protected_bytes} bytes; "
            f"the input budget is {max_bytes}. Reduce referenced document text or redundant "
            "working-memory detail; instructions were not dropped."
        )
    exchanges = _complete_exchanges(history)
    if encoded_message_bytes(protected + _flatten(exchanges)) <= max_bytes:
        return deepcopy(protected + _flatten(exchanges))
    first = max(0, len(exchanges) - recent_exchange_count)
    selected = None
    while first < len(exchanges):
        selected = _fit_exchanges(protected, exchanges[first:], max_bytes, set(text_tool_names))
        if selected is not None:
            break
        first += 1
    if selected is None:
        if persist_exchange is None:
            raise CompactionBudgetError(
                "The newest complete exchange cannot fit with the binding instructions and current work memory. "
                "Its reasoning, arguments, or non-text result require a durable artifact reference. "
                "No API request was made."
            )
        first = len(exchanges) - 1
        selected = [_recover_oversized_exchange(protected, exchanges[first], max_bytes, persist_exchange)]
    # Grow a contiguous suffix without replacing newer evidence with older logs.
    while first > 0:
        # The chosen recent suffix is now protected from further clipping.
        fitted = _fit_exchanges(protected + _flatten(selected),
                                [exchanges[first - 1]], max_bytes, set(text_tool_names))
        if fitted is None:
            break
        selected, first = fitted + selected, first - 1
    result = protected + _flatten(selected)
    if encoded_message_bytes(result) > max_bytes:
        raise AssertionError("Compaction exceeded its input budget")
    return deepcopy(result)
