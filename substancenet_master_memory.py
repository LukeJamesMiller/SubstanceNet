"""Deterministic context compaction for the master supervisor.

Keep binding instructions and explicit working memory intact. Retain recent
complete Responses API tool exchanges, including their reasoning items. Only
plain text logs from the named text tools may be shortened; call arguments,
status metadata, reasoning, and multimodal outputs are never shortened.
"""
from copy import deepcopy
import json


CONTEXT_PREFIX = "SubstanceNet master working memory (current snapshot):\n"
OWNER_UPDATE_PREFIX = "Updated owner instructions:\n"
OMITTED_LOG_PREFIX = (
    "[Earlier tool log omitted by local context compaction; "
    "the complete result remains in the durable tool journal.]\n"
)


class CompactionBudgetError(ValueError):
    """Binding context or an indivisible exchange exceeds the input budget."""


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


def compact_master_messages(base_messages, messages, context, max_bytes, *,
                            recent_exchange_count=8, text_tool_names=("run_shell",)):
    """Return a bounded, API-valid history with fresh explicit working memory.

    ``messages`` must start with ``base_messages``. ``context`` is the complete
    current durable snapshot supplied by the coordinator, including its plan,
    completed actions, decisions, evidence paths, and next action. It is never
    clipped. Current owner-update messages are complete control snapshots in
    this runtime, so retain the newest one and discard superseded snapshots.

    Prefer the latest eight complete exchanges and retain more when they fit.
    On overflow, shorten text-tool logs before dropping older exchanges. Keep
    all reasoning and arguments belonging to retained calls. Unknown tool and
    multimodal results stay opaque. Inputs are not mutated. Repeated calls
    replace the one context snapshot rather than accumulating summaries.

    If protected instructions/context or the newest indivisible exchange cannot
    fit, raise a local actionable error. Do not silently discard instructions or
    pay for an API request that cannot carry the current task.
    """
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if type(recent_exchange_count) is not int or recent_exchange_count <= 0:
        raise ValueError("recent_exchange_count must be a positive integer")
    if list(messages[:len(base_messages)]) != list(base_messages):
        raise CompactionHistoryError("History does not begin with the current binding base messages")
    if any(not isinstance(item, dict) for item in messages):
        raise CompactionHistoryError("Expected dictionary API messages")
    history, latest_owner_update = [], None
    for item in messages[len(base_messages):]:
        if _is_old_context(item):
            continue
        if _content_text(item).startswith(OWNER_UPDATE_PREFIX):
            latest_owner_update = item
        else:
            history.append(item)
    protected = list(base_messages)
    if latest_owner_update is not None:
        protected.append(latest_owner_update)
    protected.append({"role": "user", "content": CONTEXT_PREFIX + json.dumps(context, ensure_ascii=False)})
    protected_bytes = encoded_message_bytes(protected)
    if protected_bytes > max_bytes:
        raise CompactionBudgetError(
            f"Binding instructions and current work memory require {protected_bytes} bytes; "
            f"the input budget is {max_bytes}. Reduce referenced document text or redundant "
            "working-memory detail, or explicitly raise repair_max_input_bytes; instructions were not dropped."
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
        raise CompactionBudgetError(
            "The newest complete exchange cannot fit with the binding instructions and current work memory. "
            "Its reasoning, arguments, or non-text result are indivisible; use a durable artifact reference "
            "for oversized results or explicitly raise repair_max_input_bytes. No API request was made."
        )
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
