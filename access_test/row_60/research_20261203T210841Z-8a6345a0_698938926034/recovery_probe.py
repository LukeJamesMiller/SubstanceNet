"""Run bounded row 60 probes with the established receipt and quarantine logic."""

import importlib.util
from pathlib import Path
import sys

DIRECTORY = Path(__file__).resolve().parent
ORIGINAL = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_408bb756f286' / 'probe.py'
NEW_HOSTS = {'github.com', 'api.github.com', 'raw.githubusercontent.com', 'docs.github.com'}


def main():
    """Configure the existing probe to write only to the new artifact directory."""
    sys.dont_write_bytecode = True
    module_spec = importlib.util.spec_from_file_location('original_probe', ORIGINAL)
    original_probe = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(original_probe)
    original_probe.EVIDENCE = DIRECTORY / 'evidence'
    original_probe.QUARANTINE = Path.home() / '.substancenet-private-quarantine' / DIRECTORY.name
    original_probe.HOSTS.update(NEW_HOSTS)
    original_probe.main()


if __name__ == '__main__':
    main()
