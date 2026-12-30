"""Model transport and accounting boundary. No standalone production budget.

A deployment must supply a gateway over the existing master ledger, already
opened under the shared supervisor lock. This module never creates a new run,
changes limits or guesses model prices. Each retry is separately reserved.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import math


class AccountingFault(Exception):
    """No new inference was submitted; accounting needs recovery."""


def definitely_not_sent(error):
    """Only a typed pre-request transport failure, not a message heuristic."""
    try:
        import httpx
    except ImportError:
        return False
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        if isinstance(error, (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout)):
            return True
        # Read/write errors may follow transmission. Do not walk through them.
        if isinstance(error, httpx.TransportError):
            return False
        error = error.__cause__
    return False


class ContextTooLarge(Exception):
    """A known rejected input, not an ambiguous billed request."""


class RequestUncertain(Exception):
    """Keep the original liability; another attempt may be independently reserved."""


class RequestRejected(Exception):
    """A known failure before acceptance; the agent can preserve its work."""


class RetryableRequest(Exception):
    """Known rejected transient request (such as a rate limit)."""
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


class BudgetUnavailable(Exception):
    """The existing accounting implementation refused a request."""


class ContextUnaffordable(BudgetUnavailable):
    """The complete input leaves too little room for a response."""


class LedgerGateway:
    """Serialize the installed ledger on one thread, including construction.

    The actual ledger methods, schema and pricing remain in the installed
    runtime. The caller supplies a factory for the *existing* locked ledger.
    All supervisor/child requests use the same gateway. This is an adapter,
    not an independent accounting system. Verify installed API at cutover.
    """
    def __init__(self, ledger_factory, estimate_usage_cost, *, budget_exceeded=(), lookup_request=None, exposure_limit=5.0, exposure_path=None):
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='accounting')
        self.pricing = estimate_usage_cost
        self.budget_exceeded = budget_exceeded
        self.lookup_request = lookup_request
        self.exposure_limit = exposure_limit
        self.exposure_path = exposure_path
        self._reservation_costs = {}
        from .state import read
        self._uncertain = read(exposure_path, {}) if exposure_path is not None else {}
        try:
            self.ledger = self.executor.submit(ledger_factory).result()
            import inspect
            self._bounded_ledger = (
                'unresolved_exposure_limit_usd' in inspect.signature(self.ledger.start_request).parameters
                and callable(getattr(self.ledger, 'pending_requests', None))
            )
        except BaseException:
            self.executor.shutdown(wait=True)
            raise

    def _call(self, function, *args, **kwargs):
        return self.executor.submit(function, *args, **kwargs).result()

    def price(self, model, usage):
        cost = self._call(self.pricing, model, usage)
        if type(cost) not in (int, float) or not math.isfinite(cost) or cost < 0:
            raise ValueError('Installed pricing returned an invalid cost')
        return cost

    def reserve(self, model, role, input_tokens_upper_bound, max_output_tokens):
        cost = self.price(model, {'input_tokens': input_tokens_upper_bound, 'output_tokens': max_output_tokens})
        def start():
            reservation = max(cost, .000001)
            if self._bounded_ledger:
                # The existing SQLite transaction checks the union of orphaned
                # rows and known uncertain calls, plus both monetary caps.
                # Do not run the legacy strict precheck before that transaction.
                self._refresh_pending_exposure()
                identifier = self.ledger.start_request(
                    model, role, reservation_usd=reservation,
                    unresolved_exposure_limit_usd=self.exposure_limit,
                    uncertain_request_ids=tuple(self._uncertain),
                )
            else:
                # Retain strict admission for ledger implementations without
                # the explicit bounded-reservation capability.
                exposure = sum(self._uncertain.values())
                if exposure and exposure + cost > self.exposure_limit:
                    raise BudgetUnavailable(f"Unreconciled exposure ${exposure:.2f}; new reservation ${cost:.2f} would cross the ${self.exposure_limit:.2f} recovery allowance. Local jobs continue.")
                self.ledger.check_available()
                identifier = self.ledger.start_request(model, role, reservation_usd=reservation)
            self._reservation_costs[identifier] = max(cost, .000001)
            return identifier
        try:
            return self._call(start)
        except BudgetUnavailable:
            raise
        except self.budget_exceeded as error:
            # The installed budget exception is authoritative. Do not
            # misreport a database or permission fault as an exhausted budget.
            raise BudgetUnavailable(type(error).__name__ + ': ' + str(error)) from error
        except Exception as error:
            raise AccountingFault('Accounting admission failed before inference: ' + type(error).__name__ + ': ' + str(error)) from error

    def settle(self, reservation, usage, response_id):
        def settle():
            cost = self.ledger.finish_request(reservation, usage, response_id)
            self._clear_exposure(reservation)
            return cost
        return self._call(settle)

    def reject(self, reservation):
        def reject():
            result = self.ledger.reject_request(reservation)
            self._clear_exposure(reservation)
            return result
        return self._call(reject)

    def _save_exposure(self):
        if self.exposure_path is not None:
            from .state import write
            write(self.exposure_path, self._uncertain)

    def _clear_exposure(self, reservation):
        self._reservation_costs.pop(reservation, None)
        self._uncertain.pop(str(reservation), None)
        self._save_exposure()

    def uncertain(self, reservation):
        # The actual ledger remains authoritative. Track only ambiguous
        # submissions separately so persistent outages stop consuming reservations.
        def record():
            amount = self._reservation_costs.get(reservation)
            if amount is None and self.lookup_request:
                entry = self.lookup_request(self.ledger,reservation)
                if entry and entry.get('state')=='pending':amount=entry.get('reservation_usd')
            if amount is not None:
                if self._bounded_ledger:
                    self.ledger.mark_request_uncertain(reservation)
                self._uncertain[str(reservation)] = amount
                self._save_exposure()
            return {'reservation': reservation, 'state': 'retained_pending'}
        return self._call(record)

    def reconcile(self, receipt):
        """Settle a saved response only with authoritative request-state evidence.

        A request with no usage receipt is not guessed or refunded. Production
        supplies a read-only lookup against the installed ledger's schema.
        """
        if not self.lookup_request or not receipt.get('usage') or not receipt.get('response_id'):
            return {'state': 'liability_retained'}
        def recover():
            entry = self.lookup_request(self.ledger, receipt['reservation'])
            if not entry:
                return {'state': 'liability_retained'}
            if entry['state'] == 'pending':
                cost = self.ledger.finish_request(receipt['reservation'], receipt['usage'], receipt['response_id'])
                self._clear_exposure(receipt['reservation'])
                return {'state': 'settled', 'cost': cost}
            if entry.get('response_id') == receipt['response_id'] and entry['state'] in ('complete', 'completed', 'settled'):
                self._clear_exposure(receipt['reservation'])
                return {'state': 'settled', 'cost': entry.get('charge_usd')}
            return {'state': 'liability_retained', 'ledger_state': entry['state']}
        return self._call(recover)

    def _refresh_pending_exposure(self):
        """Recover known ambiguous reservations directly from the ledger.

        Missing sidecar entries cannot hide an orphan. Keep valid positive
        reservations for reporting; admission independently rejects any
        uncertain row lacking a valid reservation.
        """
        pending = self.ledger.pending_requests()
        recovered = {str(item['request_id']): item['reservation_usd'] for item in pending
                     if (not item['active'] or str(item['request_id']) in self._uncertain)
                     and isinstance(item['reservation_usd'], (int, float))
                     and math.isfinite(item['reservation_usd']) and item['reservation_usd'] > 0}
        if recovered != self._uncertain:
            self._uncertain = recovered
            self._save_exposure()

    def refresh_exposure(self):
        """Remove exposure only when the installed ledger establishes settlement.

        Pending/unknown entries remain liabilities. A provider aggregate is not
        evidence that an individual ambiguous request was never submitted.
        """
        if self._bounded_ledger:
            return self._call(self._refresh_pending_exposure)
        if not self.lookup_request:return
        def refresh():
            changed=False
            for identifier in list(self._uncertain):
                entry=self.lookup_request(self.ledger,identifier)
                if entry and entry.get('state') in ('complete','completed','settled','rejected','not_sent'):
                    self._uncertain.pop(identifier,None);self._reservation_costs.pop(identifier,None);changed=True
            if changed:self._save_exposure()
        self._call(refresh)

    def totals(self):
        def totals():
            if self._bounded_ledger:
                self._refresh_pending_exposure()
            result = self.ledger.totals()
            if not isinstance(result, dict):
                return result
            return {**result, "unreconciled_exposure_usd": sum(self._uncertain.values()),
                    "unreconciled_exposure_limit_usd": self.exposure_limit}
        return self._call(totals)

    def close(self):
        try:
            close = getattr(self.ledger, 'close', None)
            if close:
                self._call(close)
        finally:
            self.executor.shutdown(wait=True)


class ResponsesBackend:
    """One priced transport attempt; the session retries with new reservations.

    SDK retries remain disabled deliberately: hidden retries could send multiple
    billable requests under one reservation. The session supplies cancellable
    backoff and retains uncertain liabilities rather than stopping on them.
    """
    def __init__(self, accounting, client=None, max_output_tokens=25000, api_timeout=None, input_token_bound=None, count_input=True):
        if client is None:
            from openai import OpenAI, DefaultHttpxClient
            client = OpenAI(max_retries=0, http_client=DefaultHttpxClient(follow_redirects=False))
        self.accounting = accounting
        self.client = client
        self.max_output_tokens = max_output_tokens
        self.api_timeout = api_timeout
        self.input_token_bound = input_token_bound
        self.count_input = count_input

    def validate_model(self, model):
        self.accounting.price(model, {'input_tokens': 1, 'output_tokens': 1})

    def _reserve_response(self, model, role, bound, requested):
        """Downsize only a refused, unsent request. Keep the ledger authoritative."""
        gateway = self.accounting
        try:
            return gateway.reserve(model, role, bound, requested), requested
        except BudgetUnavailable as refusal:
            if not isinstance(gateway, LedgerGateway) or not gateway._bounded_ledger:
                raise
            totals = gateway.totals()
            available = totals.get('remaining_usd')
            exposure = totals['unreconciled_exposure_usd']
            limit = totals['unreconciled_exposure_limit_usd']
            if (not all(type(n) in (int, float) and math.isfinite(n) for n in (available, exposure, limit))
                    or available <= 0 or exposure < 0 or (exposure and exposure >= limit)):
                raise

            def fits(tokens):
                price = max(.000001, gateway.price(model, {'input_tokens': bound, 'output_tokens': tokens}))
                # remaining_usd already accounts for pending run and project reservations.
                return price <= available and (not exposure or exposure + price <= limit)

            if fits(requested):
                raise  # No evidence that the rejection was due to the request size.
            # Avoid spending a large input charge for a token fragment. Prefer a
            # compact context when even a small working reply cannot be reserved.
            lo, hi = min(1024, requested), requested - 1
            if not fits(lo):
                raise ContextUnaffordable(str(refusal)) from refusal
            while lo < hi:
                mid = (lo + hi + 1) // 2
                if fits(mid):
                    lo = mid
                else:
                    hi = mid - 1
            # Another worker may have reserved funds. Re-check atomically, once.
            return gateway.reserve(model, role, bound, lo), lo

    def respond(self, messages, tools, model, effort, role, on_reservation,
                *, on_response=None, output_tokens=None):
        # Count the exact submitted input and tools before reserving inference.
        # An older SDK without this method may use a caller-supplied tokenizer;
        # retain the conservative fallback rather than invent a model price.
        count = getattr(getattr(self.client.responses, 'input_tokens', None), 'count', None) if self.count_input else None
        count_basis = 'conservative UTF-8 byte upper bound (legacy SDK)'
        if self.input_token_bound is not None:
            bound = self.input_token_bound(messages, tools, model)
            count_basis = 'configured input token counter'
        elif count is not None:
            try:
                bound = count(model=model, input=messages, tools=tools).input_tokens
                count_basis = 'provider input_tokens.count'
            except Exception as error:
                status = getattr(error, 'status_code', None)
                if status in (404, 405, 501):
                    bound = len(json.dumps([messages, tools], ensure_ascii=False).encode('utf8')) + 4096
                elif status == 400 and ('context length' in str(error).lower() or getattr(error, 'code', None) == 'context_length_exceeded'):
                    raise ContextTooLarge(str(error)) from error
                elif status in (400, 401, 403, 422):
                    raise RequestRejected('Token count: ' + str(error)) from error
                else:
                    raise RetryableRequest('Input token counting unavailable; no inference reserved: ' + str(error)) from error
        else:
            bound = len(json.dumps([messages, tools], ensure_ascii=False).encode('utf8')) + 4096
        if type(bound) is not int or bound <= 0:
            raise RequestRejected('Invalid input token reservation bound; no request sent')
        requested = self.max_output_tokens if output_tokens is None else output_tokens
        reservation, allowance = self._reserve_response(model, role, bound, requested)
        try:
            options = {'max_retries': 0}
            if self.api_timeout is not None:
                options['timeout'] = self.api_timeout
            submit = self.client.with_options(**options).responses.create
            on_reservation(reservation)
        except BaseException:
            self.accounting.reject(reservation)  # No API submission yet.
            raise
        try:
            response = submit(
                model=model, input=messages, tools=tools, reasoning={'effort': effort},
                include=['reasoning.encrypted_content'], store=False,
                max_output_tokens=allowance, parallel_tool_calls=False)
        except Exception as error:
            status = getattr(error, 'status_code', None)
            code = getattr(error, 'code', None)
            if status in (400, 401, 403, 404, 422, 429):
                self.accounting.reject(reservation)
                if status == 400 and (code == 'context_length_exceeded' or
                        'context length' in str(error).lower() or 'context window' in str(error).lower()):
                    raise ContextTooLarge(str(error)) from error
                if status == 429 and code not in ('insufficient_quota', 'billing_hard_limit_reached'):
                    headers = getattr(getattr(error, 'response', None), 'headers', {})
                    try:
                        delay = float(headers.get('retry-after', 0))
                        delay = delay if math.isfinite(delay) and delay > 0 else None
                    except (ValueError, TypeError):
                        delay = None
                    raise RetryableRequest(f'Rate limit: {error}', delay) from error
                raise RequestRejected(f'{type(error).__name__}: {error}') from error
            if definitely_not_sent(error):
                self.accounting.reject(reservation)
                raise RetryableRequest(f"Connection not established; reservation released: {type(error).__name__}: {error}") from error
            self.accounting.uncertain(reservation)
            raise RequestUncertain(f'Request {reservation}: {type(error).__name__}: {error}') from error
        details = getattr(response, 'incomplete_details', None)
        receipt = {'reservation': reservation, 'response_id': response.id,
                   'requested_max_output_tokens': requested,
                   'usage': response.usage.model_dump(mode='json') if response.usage is not None else None,
                   'max_output_tokens': allowance, 'input_token_count': bound, 'input_count_basis': count_basis, 'status': getattr(response, 'status', None),
                   'incomplete_reason': getattr(details, 'reason', None), 'accounting_state': 'pending'}
        result = {'items': [item.model_dump(mode='json', exclude_none=True) for item in response.output],
                  'receipt': receipt}
        # A successful response is more valuable than its billing handshake.
        # Persist it before settlement so an ambiguous settlement never forces
        # a second inference or discards completed reasoning/tool requests.
        if on_response is not None:
            on_response(result)
        try:
            if receipt['usage'] is not None:
                receipt['cost'] = self.accounting.settle(reservation, receipt['usage'], response.id)
                receipt['accounting_state'] = 'settled'
            else:
                self.accounting.uncertain(reservation)
        except Exception as error:
            receipt['accounting_issue'] = f'{type(error).__name__}: {error}'
            try:
                self.accounting.uncertain(reservation)
            except Exception:
                pass
            # Keep the reservation, and use the known response. A later
            # read-only ledger lookup can reconcile it without another API call.
        return result

    def reconcile(self, receipt):
        return self.accounting.reconcile(receipt)

    def totals(self):
        return self.accounting.totals()
