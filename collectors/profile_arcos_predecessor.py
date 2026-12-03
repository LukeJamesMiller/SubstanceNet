"""Record heading dates without treating report runs or PDF creation as publication."""
import argparse
import json
import re

from pypdf import PdfReader
from census_gazetteer import SNAPSHOTS, digest, save_json

RUN_DATE = re.compile(r'Run Date:\s*(\d{2}/\d{2}/\d{4})')
POPULATION = re.compile(r'Population Year:\s*(\d{4})')
PROFILE = '2015-report-headings.json'


def profile(snapshot):
    """Read the first two pages to retain the report dates and stated denominator year."""
    directory = SNAPSHOTS/snapshot/'row_22'
    manifest = json.loads((directory/'manifest.json').read_text())
    records = {}
    for path in sorted(directory.glob('2015*.pdf')):
        checksum = digest(path.read_bytes())
        assert manifest['files'][path.name] == checksum
        reader = PdfReader(path)
        text = '\n'.join(page.extract_text() for page in reader.pages[:2])
        dates = set(RUN_DATE.findall(text))
        years = set(POPULATION.findall(text))
        assert len(dates) == 1 and len(years) <= 1
        records[path.name] = dict(sha256=checksum, run_date=dates.pop(),
            population_year=next(iter(years), 'not stated on inspected pages'),
            pdf_creation=reader.metadata.creation_date.isoformat(), pages=len(reader.pages))
    assert len(records) == 6
    save_json(directory/PROFILE, records)
    manifest['files'][PROFILE] = digest((directory/PROFILE).read_bytes())
    save_json(directory/'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    profile(parser.parse_args().snapshot)
