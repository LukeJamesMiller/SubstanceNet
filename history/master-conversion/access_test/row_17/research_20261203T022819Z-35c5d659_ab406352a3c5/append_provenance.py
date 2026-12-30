"""Print the provenance tables and address definitions for the Medicaid access record."""

import json

from probe import PRIOR, ROOT, request_plan

PREVIOUS = {
    'legacy-catalog': 'catalog', 'api-faq': 'faq', 'works-policy': 'works',
    'works-current': 'works-current', 'data-robots': 'data-robots',
    'data-robots-final': 'data-robots-final', 'cms-robots': 'cms-robots',
    'works-robots': 'works-robots',
}
EXTRA_PREVIOUS = {'api-guide': 'guide', 'rural': 'announcement', 'catalog-headers': 'modern'}
COLUMN_HEADINGS = ('| Request and address | UTC | HTTP | Body bytes | SHA-256 of body | Files |\n'
                   '|---|---|---:|---:|---|---|')
EXTRA_LINKS = {
    'dated': 'https://data.cms.gov/data-api/v1/dataset/d590fa00-5d4e-4220-a1ba-e3bc9fd7d547/data',
    'latest': 'https://data.cms.gov/data-api/v1/dataset/c37ebe6d-f54f-4d7d-861f-fefe345554e6/data',
    'viewer': 'https://data.cms.gov/data-api/v1/dataset/c37ebe6d-f54f-4d7d-861f-fefe345554e6/data-viewer',
    'map': 'https://go.cms.gov/opioidheatmap',
}


def table_row(metadata, identifier, prefix=''):
    """Render base request metadata and distinguish HEAD replies from downloads."""
    body = metadata.get('body_path', f'evidence/{identifier}.txt')
    files = f'[request]({prefix}requests/{identifier}.json)'
    if metadata['body_saved']:
        files += f'; [body]({prefix}{body})'
    return (f"| {metadata['method']} <{metadata['address']}> | {metadata['utc']} | {metadata['status']} | "
            f"{metadata['bytes']:,} | `{metadata['sha256']}` | {files} |")


def main():
    """Print stable links based on captured request addresses, not guessed URL strings."""
    references = dict(EXTRA_LINKS)
    print('\n' + COLUMN_HEADINGS)
    for identifier, label in PREVIOUS.items():
        metadata = json.loads((PRIOR / 'requests' / (identifier + '.json')).read_bytes())
        print(table_row(metadata, identifier, '../../row_16/'))
        references[label] = metadata['address']
    for identifier, label in EXTRA_PREVIOUS.items():
        metadata = json.loads((PRIOR / 'requests' / (identifier + '.json')).read_bytes())
        references[label] = metadata['address']
    print('\nThe [2019 announcement evidence](../../row_16/evidence/rural.sanitized.txt) is explicitly sanitized; '
          'see the [original request metadata](../../row_16/requests/rural.json) and '
          '[redaction manifest](../../row_16/redactions.json). No historical numerical edition was fetched.')
    print('\n## Request log\n\nAll 23 requests used the specified User-Agent and the saved 10-second crawl delay. '
          'HEAD hashes represent zero body bytes, not the remote file. '
          'The source returned the two PDF bodies in their original bytes. '
          'The probe uses a `.txt` suffix for all original bodies. No new response required redaction.\n')
    print(COLUMN_HEADINGS)
    records = [json.loads(path.read_bytes()) for path in (ROOT / 'requests').glob('*.json')]
    for metadata in sorted(records, key=lambda entry: entry['utc']):
        identifier = next(name for name, route in request_plan().items() if tuple(route) == (metadata['method'], metadata['address']))
        print(table_row(metadata, identifier))
        references['csv' if identifier == 'csv-headers' else identifier] = metadata['address']
    print()
    for label, address in sorted(references.items()):
        print(f'[{label}]: {address}')


if __name__ == '__main__':

    main()
