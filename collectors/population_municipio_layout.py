"""Retrieve the linked Vintage 2020 Puerto Rico municipio totals layout."""
from urllib.parse import urljoin
import json

from census_population import digest, policies
from population_component_layouts import DOCUMENTS, retrieve

INDEX = DOCUMENTS/'index-2020.html'
NAME = 'prm-est2020.pdf'
LAYOUT = DOCUMENTS/NAME


def collect():
    """Verify the existing index and policies before requesting the linked PDF."""
    metadata = json.loads(INDEX.with_suffix('.html.json').read_text())
    body = INDEX.read_bytes()
    assert digest(body) == metadata['sha256'] and f'href="{NAME}"'.encode() in body
    _, rules = policies(False)
    retrieve(urljoin(metadata['address'], NAME), LAYOUT, rules)


if __name__ == '__main__':
    collect()
