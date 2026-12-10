"""Collect distinct BEA county levels from the public iTable form, not the keyed API."""
import argparse
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit

from bea_capture import capture, EVIDENCE

FORM = 'https://apps.bea.gov/iTable/core/data/app/GetSteps'
YEAR_VECTOR = '2025,2024,2023,2022,2021,2020,2019,2018,2017'
STEP_VECTOR = (1, 29, 25, 31, 26, 27, 30)
JOBS = {
    'cainc1-personal-income': ('20', '1', STEP_VECTOR, YEAR_VECTOR),
    'cagdp1-real-gdp': ('533', '1', STEP_VECTOR + (30,), YEAR_VECTOR),
    'cagdp1-current-dollar-gdp': ('533', '3', STEP_VECTOR + (30,), YEAR_VECTOR),
    'cainc30-line-inventory': ('12', '-1', STEP_VECTOR[:5], YEAR_VECTOR),
    'cainc30-income-maintenance': ('12', '60', STEP_VECTOR, YEAR_VECTOR),
    'cainc30-unemployment-insurance': ('12', '70', STEP_VECTOR, YEAR_VECTOR),
    'cainc30-retirement-and-other': ('12', '80', STEP_VECTOR, YEAR_VECTOR),
}
PAUSE_SECONDS = 4


def verify_route():
    """Apply longest path matching to BEA's simple literal Allow/Disallow rules."""
    robots = (EVIDENCE / 'apps-robots.txt').read_text().splitlines()
    lines = [line.strip() for line in robots if line.strip()]
    assert lines[0] == 'User-agent: *'
    possible = []
    for line in lines[1:]:
        instruction, _, prefix = line.partition(': ')
        assert instruction in {'Allow', 'Disallow'} and prefix.startswith('/')
        if urlsplit(FORM).path.startswith(prefix):
            possible.append((len(prefix), instruction == 'Allow'))
    assert max(possible)[1], f'Robots forbids {FORM}'
    assert (EVIDENCE / 'reproduction.html').is_file()


def query(job):
    """Submit the published All counties option with exact study-year selections."""
    table, statistic, steps, years = JOBS[job]
    options = [('TableId', table), ('Major_Area', '4'), ('State', 'XX'),
               ('Area', 'XX'), ('Statistic', statistic), ('Unit_of_measure', 'Levels'),
               ('Year', years), ('YearBegin', '-1'), ('Year_End', '-1')]
    capture('POST', job + '.json', FORM, {'appid': 70, 'steps': steps, 'data': options})


def main():
    """Run only explicitly named jobs in finite batches with spacing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jobs', nargs='+', choices=tuple(JOBS))
    args = parser.parse_args()
    verify_route()
    for index, job in enumerate(args.jobs):
        if index:
            sleep(PAUSE_SECONDS)
        query(job)


if __name__ == '__main__':
    main()
