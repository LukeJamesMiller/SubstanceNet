"""Inspect structure and public notes without exporting the private test data."""
import io
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ElementTree
from zipfile import ZipFile

from probe import ROOT, QUARANTINE, guard

ARCHIVE = QUARANTINE / 'zip-2022.zip'
EXTRACTOR = ROOT / 'pdf_extract.bin'
NOTES = 'NFLIS Public Use.pdf'
CELL_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
TABLE_PATTERN = re.compile(r'2022NFLISWebsiteTable[1-5]\.(?:xlsx|pdf)')
SUMMARY_PATTERN = re.compile(r'\bnotes?\b|\bsource\b|\bsuppress|^\s*\*|laborator|report counts|national estimates|state counts', re.I)


def note_lines(package, name):
    """Extract notes temporarily and omit data lines from terminal output."""
    with tempfile.NamedTemporaryFile(suffix='.pdf', dir=ROOT) as temporary:
        temporary.write(package.read(name))
        temporary.flush()
        content = subprocess.check_output([str(EXTRACTOR), temporary.name])
        assert not guard(content), 'Credential pattern detected in PDF text'
    for line in content.decode().splitlines():
        if SUMMARY_PATTERN.search(line):
            print(' '.join(line.split()))


def inspect_spreadsheet(package, name):
    """Check that each workbook has populated sheet XML and report dimensions."""
    with ZipFile(io.BytesIO(package.read(name))) as workbook:
        assert workbook.testzip() is None
        worksheet_paths = [path for path in workbook.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', path)]
        assert worksheet_paths
        for path in worksheet_paths:
            document = ElementTree.fromstring(workbook.read(path))
            rows = document.findall(f'.//{CELL_NS}row')
            cells = document.findall(f'.//{CELL_NS}c')
            assert rows and cells
            print(f'{name} {path}: {len(rows)} stored rows, {len(cells)} stored cells')


def inspect_archive():
    """Verify ZIP integrity, expected members, and the five workbook structures."""
    with ZipFile(ARCHIVE) as package:
        assert package.testzip() is None
        assert len(package.namelist()) == 11
        assert NOTES in package.namelist()
        for member in package.namelist():
            if member == NOTES:
                continue
            assert TABLE_PATTERN.fullmatch(member)
            if member.endswith('.xlsx'):
                inspect_spreadsheet(package, member)
            else:
                print(member)
                note_lines(package, member)


if __name__ == '__main__':
    inspect_archive()
