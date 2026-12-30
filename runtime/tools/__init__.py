"""Portable, read-only access to a private SubstanceNet master."""
from .read_master import MasterIntegrityError, MasterLookupError
from .substancenet_dataset import (MissingVolumeError, RECORD_ID_COLUMN,
                                   NATIVE_ORDINAL_COLUMN, SubstanceNetMaster)

__version__ = "0.1.0"
__all__ = [
    "SubstanceNetMaster", "MissingVolumeError", "MasterIntegrityError",
    "MasterLookupError", "RECORD_ID_COLUMN", "NATIVE_ORDINAL_COLUMN",
]
