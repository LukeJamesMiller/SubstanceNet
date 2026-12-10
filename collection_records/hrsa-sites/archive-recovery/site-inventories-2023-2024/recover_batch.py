#!/usr/bin/env python3
"""Recover a bounded set of indexed HRSA site workbooks in the private workspace."""
import argparse
import os
from pathlib import Path
import sys

REPOSITORY = Path(os.environ['SUBSTANCENET_REPO']).resolve(strict=True)
WORKSPACE = Path(os.environ['SUBSTANCENET_JOB_DIR']).resolve(strict=True)
FIRST_CHOICES = ('20230322140549', '20240602031422')
ALTERNATIVE_CHOICES = ('20230526164559', '20240303101758', '20240720074742')
sys.path.insert(0, str(REPOSITORY / 'collectors'))
from recover_hrsa_site_years import CAPTURES, recover
import validate_hrsa_original as validation

# Interpret the historical display format only for the coverage check.
validation.DATE_FORMATS += ('%Y/%m/%d',)


def main():
    """Use the published read-only recovery checks with explicit private output."""
    choices = FIRST_CHOICES + ALTERNATIVE_CHOICES
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', nargs='+', choices=choices)
    arguments = parser.parse_args()
    failures = []
    for capture in arguments.captures:
        print(f'Checking indexed workbook {capture}', flush=True)
        CAPTURES[capture] = 'xlsx'
        try:
            recover(WORKSPACE, capture)
        except (RuntimeError, ValueError, KeyError, OSError) as error:
            failures.append(capture)
            print(f'{capture}: {type(error).__name__}: {error}', file=sys.stderr, flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
