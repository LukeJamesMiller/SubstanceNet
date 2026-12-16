"""Compatibility entry point for callers of the retired review overlay.

The storage and admission changes now live in the canonical engine itself.
Always use repository sources. Do not regenerate or import stale engine copies.
"""
from pathlib import Path


def prepare(repository, destination=None):
    return Path(repository).resolve()
