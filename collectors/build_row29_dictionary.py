"""Index the saved CMS Provider of Services layout PDFs and iQIES workbook offline."""
import argparse
from collections import defaultdict
import io
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from parse_row29 import CREDIT, FAMILIES, digest, read_json, save_json, screen

EVIDENCE = Path('access_test/row_29/research_20261203T022819Z-35c5d659_c5757f3d645f/evidence')
PDF_HELPER = Path('access_test/row_18/research_20261203T022819Z-35c5d659_70da8b8920f1/read_pdf.cc')
POPPLER_VERSION = '24.02.0'
WORKBOOK_HEADERS = ['POS Header', 'iQIES Data Format', 'Description', 'Definition', 'Mapping']
NAMESPACE = {'spreadsheet': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
LAYOUT_FIELD = re.compile(r'^(?P<label>\S.*?)\s+\d+\s+\d+\s+\d+\s*(?P<format>[A-Z0-9]+)?$')
LAYOUT_CATEGORY = re.compile(r'CATEGORY = "([0-9]+)"')
LAYOUT_NAME = re.compile(r'^SAS Name:\s*([A-Z0-9_]+)\s*$')
LAYOUT_PAGE = re.compile(r'^PAGE:\s*(\d+)$')
PDF_CONTINUED_HEADERS = re.compile(r'^(?:[0-9]+\)|\(SEE POSITIONS.*|[0-9]+-[0-9]+\))$')
MODULE_FILES = ('parse_row29.py', 'build_row29_dictionary.py')


def extract_definitions(text):
    """Retain each PDF definition and the context of its description across page breaks."""
    definitions = defaultdict(list)
    category = None
    page = None
    field = None
    description = None
    for line in text.splitlines():
        content = line.strip()
        category_match = LAYOUT_CATEGORY.search(content)
        page_match = LAYOUT_PAGE.fullmatch(content)
        name_match = LAYOUT_NAME.fullmatch(content)
        field_match = LAYOUT_FIELD.fullmatch(content)
        if category_match:
            category = category_match.group(1)
        elif page_match:
            page = int(page_match.group(1))
        elif name_match:
            assert description is not None, name_match.group(1)
            definitions[name_match.group(1)].append({
                **(field or {}), 'definition': ' '.join(description),
                'category_code': category, 'sas_name_printed_page': page,
            })
            description = None
            field = None
        elif content.startswith('Description:'):
            assert description is None, f'Unpaired description on page {page}'
            description = [content.removeprefix('Description:').strip()]
        elif field_match and description is None:
            field = {'publisher_label': field_match.group('label'), 'publisher_format': field_match.group('format')}
        elif content in ('VARCHAR2', 'NUMBER', 'DATE', 'CHAR') and field and description is None:
            field['publisher_format'] = content
        elif field and description is None and re.match(r'^ {3}[^ ]', line):
            field['publisher_label'] += ' ' + content
        elif description is not None and content and not (
            content.startswith(('DATE:', 'SHORT DESCRIPTION')) or content == 'TYPE'
            or PDF_CONTINUED_HEADERS.fullmatch(content)
        ):
            description.append(content)
    assert description is None
    return definitions


def workbook_definitions(payload):
    """Read exact workbook text and preserve format, label, definition and mapping sheet names."""
    with ZipFile(io.BytesIO(payload)) as workbook:
        assert workbook.testzip() is None
        selected_sheet = ElementTree.fromstring(workbook.read('xl/workbook.xml')).find('.//spreadsheet:sheet', NAMESPACE)
        assert selected_sheet.attrib['name'] == 'POS Data Dictionary'
        shared_strings = []
        for item in ElementTree.fromstring(workbook.read('xl/sharedStrings.xml')):
            shared_strings.append(''.join(node.text or '' for node in item.findall('.//spreadsheet:t', NAMESPACE)))
        sheet = ElementTree.fromstring(workbook.read('xl/worksheets/sheet1.xml'))
    definitions = defaultdict(list)
    assert sheet.findall('.//spreadsheet:row', NAMESPACE)
    for row in sheet.findall('.//spreadsheet:row', NAMESPACE):
        cells = {}
        for cell in row:
            reference = cell.attrib['r']
            value = cell.findtext('spreadsheet:v', namespaces=NAMESPACE)
            if value is not None:
                assert cell.attrib['t'] == 's' and reference[0] in 'ABCDE' and reference[1:].isdigit(), reference
                cells[reference[0]] = shared_strings[int(value)]
        if row.attrib['r'] == '1':
            assert list(cells.values()) == WORKBOOK_HEADERS
        elif cells:
            definitions[cells['A'].upper()].append({
                'publisher_field': cells['A'], 'publisher_format': cells.get('B'),
                'publisher_label': cells.get('C'), 'definition': cells.get('D'),
                'mapping_sheet': cells.get('E'), 'workbook_row': int(row.attrib['r']),
            })
    return definitions


def build_dictionary(repository, output, pdf_reader):
    """Match definitions to exact source columns, retaining and reporting any metadata gaps."""
    summary = {}
    for family in FAMILIES:
        basename = f'{family}-target-dictionary'
        receipt_path = repository / EVIDENCE / f'{basename}.json'
        receipt = read_json(receipt_path)
        dictionary_path = receipt_path.with_suffix('.body')
        payload = dictionary_path.read_bytes()
        assert len(payload) == receipt['bytes'] and digest(dictionary_path) == receipt['sha256']
        if family == 'iqies':
            definitions = workbook_definitions(payload)
        else:
            text = subprocess.check_output([str(pdf_reader), str(dictionary_path)])
            screen(text)
            definitions = extract_definitions(text.decode('utf-8'))
        directory = output / family
        manifest = read_json(directory / 'manifest.json')
        fields = manifest['fields']
        assert fields and len(fields) == len(set(fields))
        entries = []
        absent = []
        for field in fields:
            candidates = definitions.get(field.upper(), [])
            if not any(entry['definition'] for entry in candidates):
                absent.append(field)
            entries.append({'variable': field, 'source_field': field, 'definitions': candidates,
                            'storage_type': 'text', 'unit': None})
        path = directory / 'variable_dictionary.json'
        save_json(path, {'source': {'evidence_path': str(dictionary_path.relative_to(repository)), **receipt},
                         'credit': CREDIT, 'fields': entries,
                         'notes': 'Null unit means no separately verified unit; see publisher definition text. '
                                  'PDF line wrapping is joined with spaces. QIES category contexts are not narrowed to one definition. '
                                  'iQIES mapping sheet references point to the original workbook.'})
        screen(path.read_bytes())
        assert [entry['variable'] for entry in read_json(path)['fields']] == fields
        source_names = {field.upper() for field in fields}
        summary[family] = {'output_columns': len(fields), 'columns_with_publisher_definition_text': len(fields) - len(absent),
                           'columns_without_publisher_definition_text': absent,
                           'dictionary_names_absent_from_csv': sorted(definitions.keys() - source_names),
                           'definition_entries_without_extracted_label': sum(
                               not entry.get('publisher_label') for entries in definitions.values() for entry in entries),
                           'definition_entries_without_extracted_format': sum(
                               not entry.get('publisher_format') for entries in definitions.values() for entry in entries),
                           'variable_dictionary_sha256': digest(path)}
    return summary


def main():
    """Compile the existing PDF helper into private scratch, then write dictionary artifacts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    assert __debug__ and output.is_relative_to(Path.cwd()) and output != Path.cwd()
    assert not output.is_relative_to(args.repository.resolve())
    assert all((output / family).resolve().parent == output for family in FAMILIES)
    version = subprocess.check_output(['pkg-config', '--modversion', 'poppler'], text=True).strip()
    assert version == POPPLER_VERSION, 'Poppler version different from recorded extraction version'
    flags = subprocess.check_output(['pkg-config', '--cflags', '--libs', 'poppler'], text=True).split()
    with TemporaryDirectory(dir=Path.cwd(), prefix='row29-pdf-') as scratch:
        pdf_reader = Path(scratch) / 'read_pdf'
        subprocess.run(['c++', '-std=c++17', str(args.repository / PDF_HELPER), '-o', str(pdf_reader), *flags], check=True)
        summary = build_dictionary(args.repository, output, pdf_reader)
    program_hashes = {name: digest(Path(__file__).resolve().with_name(name)) for name in MODULE_FILES}
    report = output / 'dictionary_checks.json'
    save_json(report, {'poppler_version': version, 'poppler_helper_repo_path': str(PDF_HELPER),
                       'poppler_helper_sha256': digest(args.repository / PDF_HELPER),
                       'program_sha256': program_hashes, 'families': summary})
    screen(report.read_bytes())
    for family, checks in summary.items():
        print(f'{family}: defined {checks["columns_with_publisher_definition_text"]}/{checks["output_columns"]} columns', flush=True)


if __name__ == '__main__':
    main()
