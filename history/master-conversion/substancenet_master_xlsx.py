"""Streaming OOXML worksheet records with native coordinates and cell encodings."""
import posixpath
import re
import sqlite3
import tempfile
import xml.etree.ElementTree as ET
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
RID = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'


def _elements(stream, tag, parent_tag):
    parent = None
    for event, element in ET.iterparse(stream, events=('start', 'end')):
        if event == 'start' and element.tag == parent_tag:
            parent = element
        elif event == 'end' and element.tag == tag and parent is not None:
            yield element
            parent.remove(element)


def _text(element):
    return ''.join(n.text or '' for n in element.findall(NS + 't') + element.findall(NS + 'r/' + NS + 't'))


def _worksheet_member(z, name):
    workbook = ET.fromstring(z.read('xl/workbook.xml'))
    sheets = [s for s in workbook.findall(NS + 'sheets/' + NS + 'sheet') if s.get('name') == name]
    if len(sheets) != 1:
        raise ValueError(f'Expected one worksheet named {name!r}')
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    targets = [r.attrib['Target'] for r in rels if r.get('Id') == sheets[0].get(RID) and r.get('Type', '').endswith('/worksheet') and r.get('TargetMode') != 'External']
    if len(targets) != 1:
        raise ValueError('Worksheet lacks a unique internal relationship')
    target = targets[0]
    member = posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'xl/' + target)
    return member


def sole_worksheet_name(path):
    """Resolve an artifact-level selector only for an unambiguous worksheet."""
    with ZipFile(path) as z:
        workbook = ET.fromstring(z.read('xl/workbook.xml'))
        sheets = workbook.findall(NS + 'sheets/' + NS + 'sheet')
        if len(sheets) != 1:
            raise ValueError('Artifact-level workbook selector requires exactly one sheet')
        name = sheets[0].attrib['name']
        _worksheet_member(z, name)
        return name


def worksheet_member(path, name):
    with ZipFile(path) as z:
        return _worksheet_member(z, name)


def worksheet_declared_last_column(path, name):
    """Read the publisher XML dimension without scanning sheet records."""
    with ZipFile(path) as z, z.open(_worksheet_member(z, name)) as stream:
        for _, element in ET.iterparse(stream, events=('start',)):
            if element.tag == NS + 'sheetData':
                break
            if element.tag == NS + 'dimension':
                endpoint = element.attrib['ref'].split(':')[-1]
                match = re.fullmatch(r'([A-Z]+)[1-9][0-9]*', endpoint)
                if match:
                    return match[1]
                break
    raise ValueError('Worksheet has no usable declared dimension')


def worksheet_rows(path, name, width, workspace, *, first_row=1):
    """Yield (member, worksheet row number, position-aligned cell structures).

    Encoded numeric values remain lexical OOXML values with their explicit type
    and style; no date inference or formula evaluation is performed.
    """
    with ZipFile(path) as z, tempfile.TemporaryDirectory(dir=workspace) as tmp, closing(sqlite3.connect(Path(tmp) / 'strings.db')) as db:
        member = _worksheet_member(z, name)
        db.execute('CREATE TABLE strings (id INTEGER PRIMARY KEY, value TEXT NOT NULL)')
        if 'xl/sharedStrings.xml' in z.namelist():
            with z.open('xl/sharedStrings.xml') as src:
                db.executemany('INSERT INTO strings VALUES (?,?)', ((i, _text(e)) for i, e in enumerate(_elements(src, NS + 'si', NS + 'sst'))))
        with z.open(member) as src:
            previous = 0
            for row in _elements(src, NS + 'row', NS + 'sheetData'):
                ordinal = int(row.get('r', previous + 1))
                if ordinal <= previous:
                    raise ValueError('Non-increasing native worksheet row coordinates')
                previous = ordinal
                if ordinal < first_row:
                    continue
                fields = [None] * width
                col = 0
                for cell in row.findall(NS + 'c'):
                    ref = cell.get('r')
                    if ref is None:
                        col += 1
                    else:
                        match = re.fullmatch(r'([A-Z]+)([1-9][0-9]*)', ref)
                        if match is None or int(match[2]) != ordinal:
                            raise ValueError(f'Invalid cell coordinate {ref!r}')
                        col = 0
                        for letter in match[1]:
                            col = 26 * col + ord(letter) - 64
                    if not 1 <= col <= width or fields[col - 1] is not None:
                        raise ValueError(f'Duplicate or out-of-schema worksheet cell at row {ordinal}, column {col}')
                    kind = cell.get('t', 'n')
                    value = cell.findtext(NS + 'v')
                    formula = cell.find(NS + 'f')
                    inline = cell.find(NS + 'is')
                    text = _text(inline) if inline is not None else None
                    if kind == 's' and value is not None:
                        shared = db.execute('SELECT value FROM strings WHERE id=?', (int(value),)).fetchone()
                        if shared is None:
                            raise ValueError('Missing shared string index')
                        text = shared[0]
                    fields[col - 1] = dict(kind=kind, style=cell.get('s'), value=value, text=text,
                                           formula=formula.text if formula is not None else None,
                                           formula_attributes=dict(formula.attrib) if formula is not None else None)
                yield member, ordinal, fields
