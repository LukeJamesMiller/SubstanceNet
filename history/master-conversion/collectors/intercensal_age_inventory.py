"""Locate the county age-and-sex intercensal original and its own September 2025 layout."""
from urllib.parse import urljoin

from census_population import BASE, policies
from inventory_municipio_characteristics import LINK
from population_component_layouts import BASE as LAYOUT_BASE, DOCUMENTS, retrieve

DATA = BASE+'2010-2020/intercensal/county/asrh/'
LAYOUT = LAYOUT_BASE+'2010-2020/intercensal/county/'
INDEX = 'intercensal-age-data-index.html'
PDF = 'CC-EST2020INT-AGESEX.pdf'


def inventory():
    """Read the linked data inventory and verify the layout's published address."""
    _, rules = policies(False)
    listing = retrieve(LAYOUT,DOCUMENTS/'intercensal-county-index.html',rules)
    assert PDF.encode() in LINK.findall(listing)
    retrieve(urljoin(LAYOUT,PDF),DOCUMENTS/PDF,rules)
    listing = retrieve(DATA,DOCUMENTS/INDEX,rules)
    return [link.decode() for link in LINK.findall(listing) if link.lower().endswith(b'.csv') and b'agesex' in link.lower()]


if __name__ == '__main__':
    print(inventory())
