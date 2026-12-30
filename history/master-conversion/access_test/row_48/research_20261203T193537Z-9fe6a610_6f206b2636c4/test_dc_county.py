"""Run the single Q-026 direct CDC/ATSDR county CSV access test."""
from pathlib import Path
import sys

DIRECTORY = Path(__file__).resolve().parent
PRIOR_PROBE_DIRECTORY = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_ef127aaca021'
REQUEST_URL = ('https://svi2.cdc.gov/webapi/Documents/download?year=2022&type=csv'
               '&category=states_counties&name=DISTRICTOFCOLUMBIA_COUNTY')
LABEL = 'svi-2022-district-of-columbia-county'


def main():
    """Reuse the bounded, no-redirect probe with the Q-026 request and a new output directory."""
    sys.path.insert(0, str(PRIOR_PROBE_DIRECTORY))
    import probe

    probe.EVIDENCE = DIRECTORY / 'evidence'
    probe.EVIDENCE.mkdir(exist_ok=True)
    probe.fetch(LABEL, REQUEST_URL, 'GET')


if __name__ == '__main__':
    main()
