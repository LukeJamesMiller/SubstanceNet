"""Cache the linked Census layouts for national joint demographic tables."""
from urllib.parse import urljoin

from census_population import policies
from inventory_municipio_characteristics import LINK
from population_component_layouts import BASE, DOCUMENTS, retrieve

YEARS = range(2015, 2025)


def collect_layouts():
    """Use the saved directories and host rules. Preserve each edition's own PDF."""
    _, rules = policies(False)
    for year in YEARS:
        base_year = 2010 if year <= 2020 else 2020
        index = f'{BASE}{base_year}-{year}/'
        body = retrieve(index, DOCUMENTS/f'index-{year}.html', rules)
        names = [f'cc-est{year}-alldata.pdf']
        if year == 2020:
            names.append('cc-est2020-alldata6.pdf')
        for name in names:
            matches = [link.decode() for link in LINK.findall(body) if link.decode().lower() == name]
            assert matches
            link = name if name in matches else matches[0]
            retrieve(urljoin(index, link), DOCUMENTS/name, rules)


if __name__ == '__main__':
    collect_layouts()
