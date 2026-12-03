"""Inventory worksheet dimensions and populated rows before deriving county flows."""
import argparse
from collections import Counter
import json
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS, digest, save_json
from acs_commuting import ROW

NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
SHEET = 'xl/worksheets/sheet1.xml'
PROFILE = 'workbook-profile.json'
MANIFEST = 'manifest.json'


def profile(label):
    """Count cells and rows as stored, without assuming every record is a flow."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    profiles = {}
    for path in sorted(directory.glob('*.xlsx')):
        assert digest(path.read_bytes()) == manifest['files'][path.name]
        widths = Counter()
        formulas = 0
        with ZipFile(path) as archive:
            names = archive.namelist()
            assert [name for name in names if name.startswith('xl/worksheets/') and name.endswith('.xml')] == [SHEET]
            with archive.open(SHEET) as stream:
                for event, element in ElementTree.iterparse(stream):
                    if element.tag == NAMESPACE + 'row':
                        valued = [cell for cell in element if cell.find(NAMESPACE + 'v') is not None or cell.find(NAMESPACE + 'is') is not None]
                        widths[len(valued)] += 1
                        formulas += sum(cell.find(NAMESPACE + 'f') is not None for cell in element)
                        element.clear()
        profiles[path.name] = dict(sha256=manifest['files'][path.name], xml_rows=sum(widths.values()),
            valued_cells_per_row=dict(sorted(widths.items())), formula_cells=formulas)
        print(path.name, profiles[path.name]['xml_rows'], formulas, flush=True)
    assert len(profiles) == 8
    save_json(directory / PROFILE, profiles)
    manifest['files'][PROFILE] = digest((directory / PROFILE).read_bytes())
    save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
