"""Portable, read-only access to a local or public SubstanceNet master."""
from .drive_transport import (DriveTransportError, DriveRangeError,
                              PUBLIC_MASTER_FOLDER_URL, PUBLIC_MASTER_RECEIPT_ID)
from .read_master import MasterIntegrityError, MasterLookupError
from .substancenet_dataset import (MissingVolumeError, RECORD_ID_COLUMN,
                                   NATIVE_ORDINAL_COLUMN, SubstanceNetMaster)

__version__ = "0.2.0"
__all__ = [
    "SubstanceNetMaster", "MissingVolumeError", "MasterIntegrityError",
    "MasterLookupError", "RECORD_ID_COLUMN", "NATIVE_ORDINAL_COLUMN",
    "DriveTransportError", "DriveRangeError", "PUBLIC_MASTER_FOLDER_URL",
    "PUBLIC_MASTER_RECEIPT_ID",
]
