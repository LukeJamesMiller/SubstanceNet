"""Retrieve the domestic county grouped-age layouts from their indexed links."""
from census_population import policies
from population_component_layouts import BASE, DOCUMENTS, retrieve

YEARS = (2019, 2020)


def collect():
    """Read the saved directory before requesting the linked county layout."""
    _, rules = policies(False)
    for year in YEARS:
        index = f'{BASE}2010-{year}/'
        listing = retrieve(index, DOCUMENTS/f'index-{year}.html', rules)
        name = f'cc-est{year}-agesex.pdf'
        assert f'href="{name}"'.encode() in listing
        retrieve(index+name,DOCUMENTS/name,rules)


if __name__ == '__main__':
    collect()
