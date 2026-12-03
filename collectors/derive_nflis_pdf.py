"""Read and reconstruct the PDF-only 2016 DEA NFLIS-Drug Table 5."""
import argparse
import csv
import io
import json
import re
from zipfile import ZipFile

from pypdf import PdfReader
from dea_nflis import ROW, SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

ARCHIVE = '2016 Public Data.zip'
MEMBER = '2016NFLISWebsiteTable5.pdf'
TABLE = 'table-5-2016.csv'
DICTIONARY = 'variables-table-5-2016.json'
ISSUES = 'issues-table-5-2016.json'
FIRST = "2-methyl-4'-(methylthio)-2-"
CONTINUATION = 'Morpholinopropiophenone'
LAST = 'TH-PVP'
DEFINITION = 'Counts of synthetic cathinones submitted to laboratories from January 1, 2016, through December 31, 2016'
PANELS = (
    'Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho',
    'Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri',
    'Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania',
    'Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming',
)


def read_panel(page, states):
    """Verify native headings and cross-check each count against positional PDF extraction."""
    lines = page.extract_text().splitlines()
    assert DEFINITION in lines
    start = lines.index(FIRST)
    header = next(index for index, line in enumerate(lines) if line.split()[:1] == ['Drug'])
    assert ' '.join(' '.join(lines[header:start]).split()) == 'Drug '+' '.join(states)
    assert lines[start+1] == CONTINUATION
    end = next(index for index, line in enumerate(lines) if line.startswith(LAST+' '))
    records = [FIRST+'\n'+CONTINUATION+' '+lines[start+2]] + lines[start+3:end+1]
    layout_counts = []
    for line in page.extract_text(extraction_mode='layout').splitlines():
        columns = re.split(r' {2,}', line.strip())
        if len(columns) == len(states)+1 and columns[-1].isdigit():
            layout_counts.append(columns[1:])
    assert len(records) == len(layout_counts) == 58
    panel = {}
    for record, positional in zip(records, layout_counts, strict=True):
        drug, *counts = record.rsplit(' ', len(states))
        assert counts == positional and all(raw.isdigit() for raw in counts)
        assert drug not in panel
        panel[drug] = dict(zip(states, counts, strict=True))
    return panel


def derive(label):
    """Write the native state observations and compare the reloaded table to all four PDF panels."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    assert TABLE not in manifest['files']
    archive_hash = digest((directory/ARCHIVE).read_bytes())
    assert archive_hash == manifest['files'][ARCHIVE]
    release = json.loads((directory/(ARCHIVE+'.sidecar.json')).read_text())['release']
    with ZipFile(directory/ARCHIVE) as archive:
        pdf = archive.read(MEMBER)
    reader = PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) == 5 and 'Suggested Citation:' in reader.pages[-1].extract_text()
    expected, dictionary = {}, {}
    with (directory/TABLE).open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(LONG_HEADER)
        for page, headings in zip(reader.pages[:4], PANELS, strict=True):
            for drug, counts in read_panel(page, headings.split('|')).items():
                variable = f'Table 5: {drug}: count'
                dictionary[variable] = dict(source_name=drug, definition=DEFINITION, unit='reports')
                for state, raw in counts.items():
                    key = (drug, state)
                    assert key not in expected
                    expected[key] = raw
                    writer.writerow(('state', state, 'not stated', '2016-01-01', '2016-12-31', variable,
                                     raw, raw, 'observed', release))
    reconstructed = {}
    with (directory/TABLE).open(newline='') as stream:
        for row in csv.DictReader(stream):
            key = (dictionary[row['variable']]['source_name'], row['geo_code'])
            assert key not in reconstructed and row['value'] == row['value_as_published']
            reconstructed[key] = row['value_as_published']
    assert reconstructed == expected and len(dictionary) == 58 and len(expected) == 58*51
    save_json(directory/DICTIONARY, dictionary)
    save_json(directory/ISSUES, dict(archive=ARCHIVE, archive_sha256=archive_hash, member=MEMBER, member_sha256=digest(pdf),
                                    observations=len(expected), reported_zeros=list(expected.values()).count('0'),
                                    suppressed=0, native_area='51 named states or equivalents; no county identifiers',
                                    period='One calendar year. Published in 2017. No monthly values.',
                                    notes='Page 4 and page 5 contain definitions and the suggested citation. Retain the complete original.'))
    for name in (TABLE, DICTIONARY, ISSUES):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json', manifest)
    print(f'{label}: reconstructed {len(expected)} state counts')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
