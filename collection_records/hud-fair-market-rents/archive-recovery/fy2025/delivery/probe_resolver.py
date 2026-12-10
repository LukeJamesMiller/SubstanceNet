"""Use a new date and the Wayback redirect resolver, not the prior raw replay."""
from probe_index import ATTACHMENT
from recover_fmr import fetch

LOOKUP = f'https://web.archive.org/web/20250201000000id_/{ATTACHMENT}'

if __name__ == '__main__':
    fetch('february-resolver', LOOKUP)
