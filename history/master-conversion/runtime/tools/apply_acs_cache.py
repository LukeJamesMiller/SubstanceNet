"""Inspect split ACS downloads or release verified, unreferenced copies on a stopped master."""
import argparse
import os
from pathlib import Path
import sqlite3
import sys
from zipfile import BadZipFile, ZipFile

from apply_acs import MANIFEST, storage
from apply_format_support import stopped


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--preview-parts', action='store_true', help='inspect dependencies only (default)')
    group.add_argument('--release-parts', action='store_true',
                       help='verify and release independent 2017 and 2018 transport copies')
    args = parser.parse_args()
    os.umask(0o077)
    home = Path.home().resolve()
    try:
        with ZipFile(sys.argv[0]) as archive, stopped(home, wait_seconds=45) as marker:
            report = storage(home, marker, archive.read(MANIFEST), args.release_parts)
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, sqlite3.Error, RuntimeError) as error:
        sys.exit(f'Cache operation stopped: {error}')
    if args.release_parts and not report['removed_parts']:
        print('No space released. Controller remains stopped.', flush=True)
        return 3
    if args.release_parts and report['primary_free_after'] <= report['primary_free_before']:
        print('No measured increase in free space. Controller remains stopped.', flush=True)
        return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
