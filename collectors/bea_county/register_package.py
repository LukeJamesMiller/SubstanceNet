"""Register the reviewed iTable package without changing the historical transfer series."""
import argparse
from pathlib import Path
import shutil

from derive_bea_county import DEFINITIONS, digest, read_json, write_json

ROOT = Path(__file__).resolve().parents[2]
ROW = 'row_36'
PRODUCT = 'itable'
TERMS = Path('documentation/reproduction.html')
MANIFEST = 'manifest.json'
PACKAGE_MANIFEST = 'additions-manifest.json'


def register(package, snapshot):
    """Check the package inventory, qualify row-local paths and add only new files."""
    row = ROOT / 'snapshots' / snapshot / ROW
    destination = row / PRODUCT
    inventory = read_json(package / PACKAGE_MANIFEST)
    assert inventory['snapshot'] == snapshot
    assert len(inventory['files']) == 40
    assert not destination.exists()
    registered = read_json(row / MANIFEST)
    destination.mkdir()
    for name, expected in inventory['files'].items():
        original = package / name
        target = destination / name
        assert target.resolve().is_relative_to(destination.resolve())
        assert digest(original) == expected
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(original, target)
        assert digest(target) == expected
        if name.endswith('.sidecar.json'):
            receipt = read_json(target)
            relative = target.relative_to(row).as_posix().removesuffix('.sidecar.json')
            receipt['file_name'] = relative
            if 'source_row' not in receipt:
                # The collector stored documentation request receipts rather than dataset sidecars.
                receipt.update(source_row=36, source_name='BEA county personal income',
                               source_address=receipt['address'], retrieved_utc=receipt['utc'],
                               request=receipt.get('request_body', receipt['method']), file_bytes=receipt['bytes'],
                               release='Documentation retrieved with the December 2026 iTable queries',
                               status_in_source='Not applicable to documentation', snapshot=snapshot,
                               native_geography='Not applicable to documentation', native_time_step='Not applicable',
                               coverage_start='Not applicable', coverage_end='Not applicable', manual_steps='None',
                               collector={'path':'collectors/bea_county/bea_capture.py', 'commit':'Uncommitted private production execution',
                                          'sha256':digest(Path(__file__).with_name('bea_capture.py'))},
                               notes='Original documentation response. Transport fields retained.')
            else:
                receipt['collector']['path'] = 'collectors/bea_county/bea_county_jobs.py'
            receipt['terms_file'] = dict(path=(destination / TERMS).relative_to(ROOT).as_posix(),
                                         sha256=inventory['files'][TERMS.as_posix()], accepted=False)
            write_json(target, receipt)
        key = target.relative_to(row).as_posix()
        assert key not in registered['files']
        registered['files'][key] = digest(target)
    assert len(DEFINITIONS) == 6
    write_json(row / MANIFEST, registered)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('snapshot')
    arguments = parser.parse_args()
    register(arguments.package, arguments.snapshot)
