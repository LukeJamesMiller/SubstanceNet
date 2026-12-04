"""Fetch the linked record layouts for the 2020–2025 municipio age files."""
from urllib.parse import urljoin

from census_population import policies
from inventory_municipio_characteristics import DIRECTORY, LINK
from population_component_layouts import BASE, DOCUMENTS, retrieve

YEARS = range(2020, 2026)
PRODUCTS = ('agesex', 'syasex')


def layout_files():
    """Resolve one layout for each product in the saved release directories."""
    _, rules = policies(False)
    for year in YEARS:
        index = f'{BASE}{2010 if year == 2020 else 2020}-{year}/'
        body = retrieve(index, DOCUMENTS/f'index-{year}.html', rules)
        for product in PRODUCTS:
            if product == 'syasex' and year < 2023:
                continue
            name = f'{"prm" if year == 2020 else "cc"}-est{year}-{product}.pdf'
            candidates = [link.decode() for link in LINK.findall(body) if link.decode().lower() == name]
            assert candidates
            link = name if name in candidates else candidates[0]
            retrieve(urljoin(index, link), DIRECTORY/name, rules)
            print(year, product, flush=True)


if __name__ == '__main__':
    layout_files()
