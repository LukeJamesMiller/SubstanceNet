"""Read actual provider reports; never equate a delayed aggregate with a refund.

Run separately from model-facing tools. The organization Admin key remains in
this process, not in an engineering job's environment or context.
"""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def report(start, end, project, *, key_id=None, opener=urlopen):
    if not project or start >= end:
        raise ValueError('Supply a dedicated project ID and a valid UTC interval')
    secret = os.environ['OPENAI_ADMIN_KEY']
    base = [('start_time', int(start)), ('end_time', int(end)), ('project_ids', project)]
    if key_id:
        base.append(('api_key_ids', key_id))
    def pages(endpoint, params):
        result, cursor, seen = [], None, set()
        while True:
            query = base + params + ([('page', cursor)] if cursor else [])
            req = Request('https://api.openai.com/v1/' + endpoint + '?' + urlencode(query),
                          headers={'Authorization': 'Bearer ' + secret})
            with opener(req, timeout=90) as response:
                page = json.load(response, parse_float=Decimal)
            result.extend(page['data'])
            if not page.get('has_more'):
                return result
            cursor = page.get('next_page')
            if not cursor or cursor in seen:
                raise ValueError('Provider pagination did not advance')
            seen.add(cursor)
    costs = pages('organization/costs', [('bucket_width', '1d'), ('group_by', 'project_id'), ('limit', 31)])
    usage = pages('organization/usage/completions', [('bucket_width', '1h'), ('group_by', 'model'), ('limit', 168)])
    amounts = [r['amount'] for b in costs for r in b['results']]
    if any(a['currency'].lower() != 'usd' for a in amounts):
        raise ValueError('Expected USD cost amounts')
    total = sum((Decimal(str(a['value'])) for a in amounts), Decimal(0))
    counts = {}
    for bucket in usage:
        for row in bucket['results']:
            target = counts.setdefault(row.get('model') or 'unattributed', {})
            for field in ('input_tokens', 'input_cached_tokens', 'output_tokens', 'num_model_requests'):
                target[field] = target.get(field, 0) + (row.get(field) or 0)
    return {'observed_utc': datetime.now(timezone.utc).isoformat(), 'start_time': start, 'end_time': end,
            'project_id': project, 'api_key_id': key_id, 'reported_cost_usd': str(total),
            'usage_by_model': counts, 'cost_buckets': costs, 'usage_buckets': usage,
            'note': 'Provider reports are aggregate and may lag. No individual ambiguous reservation was released or settled.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', default=os.environ.get('SUBSTANCENET_OPENAI_PROJECT_ID'))
    parser.add_argument('--api-key-id', default=os.environ.get('SUBSTANCENET_OPENAI_KEY_ID'))
    parser.add_argument('--start', type=int, required=True, help='Unix UTC seconds, inclusive')
    parser.add_argument('--end', type=int, default=int(datetime.now(timezone.utc).timestamp()))
    args = parser.parse_args()
    print(json.dumps(report(args.start, args.end, args.project, key_id=args.api_key_id), indent=2, default=str))


if __name__ == '__main__':
    main()
