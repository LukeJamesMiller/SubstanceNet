"""Follow the early Census bulk directory links for Puerto Rico municipio characteristics."""
from pathlib import Path
import re
from urllib.parse import urljoin

from census_population import BASE, ROOT, policies
from population_component_layouts import retrieve

DIRECTORY = ROOT/'collectors/evidence/population/municipio-characteristics'
YEARS = range(2015, 2021)
LINK = re.compile(rb'href="([^"?#]+)"', re.I)


def inspect_tree(base, label, year, rules):
    """Retain the index even where only totals, not demographic estimates, are listed."""
    root = retrieve(base, DIRECTORY/f'{label}.html', rules)
    folders = [link.decode() for link in LINK.findall(root) if b'municip' in link.lower() and link.endswith(b'/')]
    print(year, folders, flush=True)
    for folder in folders:
        address = urljoin(base, folder)
        listing = retrieve(address, DIRECTORY/f'{label}-municipios.html', rules)
        children = [link.decode() for link in LINK.findall(listing) if b':' not in link and not link.startswith(b'/')]
        print(year, children, flush=True)
        for child in children:
            if child.endswith('/') and child != 'totals/':
                body = retrieve(urljoin(address, child), DIRECTORY/f'{label}-{Path(child).name}.html', rules)
                print(year, [link.decode() for link in LINK.findall(body) if link.lower().endswith((b'.zip', b'.csv', b'.xlsx'))], flush=True)
                if label == 'tables-2019':
                    layout, = [link.decode() for link in LINK.findall(body) if link.lower().endswith(b'agesex.pdf')]
                    retrieve(urljoin(urljoin(address, child), layout), DIRECTORY/layout, rules)


def inventory():
    """Check dataset and table listings, which have different products."""
    _, rules = policies(False)
    DIRECTORY.mkdir(exist_ok=True)
    for year in YEARS:
        inspect_tree(f'{BASE}2010-{year}/', str(year), year, rules)
        tables = BASE.replace('/datasets/', '/tables/')
        inspect_tree(f'{tables}2010-{year}/', f'tables-{year}', year, rules)


if __name__ == '__main__':
    inventory()
