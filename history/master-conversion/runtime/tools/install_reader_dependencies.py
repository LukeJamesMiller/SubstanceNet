"""Check the five optional SubstanceNet readers on the original Linux droplet."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

SYSTEM = Path('/usr/bin/python3')
WHEELS = {'openpyxl': 'openpyxl>=3.1,<4', 'pypdf': 'pypdf>=6,<7'}
DRIVERS = ('OpenFileGDB', 'ESRI Shapefile')
GDAL = ('from osgeo import gdal, ogr, osr; '
        'assert ogr.GetDriverByName("OpenFileGDB") and hasattr(ogr.Geometry, "ExportToIsoWkb")')


def probe(*cmd):
    try:
        result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=30, check=True, text=True)
        return result.stdout
    except (OSError, subprocess.SubprocessError):
        return None


def inspect_readers(data):
    # Match the interpreter selection made by the layer worker.
    local = probe(data, '-IB', '-c', 'import importlib.util; assert importlib.util.find_spec("osgeo")')
    python = data if local is not None else SYSTEM
    drivers = probe('ogrinfo', '--formats') or ''
    features = {'FileGDB': probe(python, '-IB', '-c', GDAL) is not None,
                'openpyxl': probe(data, '-IB', '-c', 'from openpyxl import load_workbook') is not None,
                'pypdf': probe(data, '-IB', '-c', 'from pypdf import PdfReader') is not None}
    features.update({name + ' preview': name in drivers for name in DRIVERS})
    return features, python


def install_readers(home, *, apply=False, system_gdal=False):
    """Return True when every feature is available. Never start or resume the controller."""
    home = Path(home).resolve()
    data = home / 'substancenet-parquet/bin/python'
    if not data.is_file():
        raise ValueError(f'Missing the existing Parquet interpreter at {data}.')
    features, python = inspect_readers(data)
    missing = [spec for name, spec in WHEELS.items() if not features[name]]
    if apply and missing:
        prefix = probe(data, '-IB', '-c', 'import sys; assert sys.prefix != sys.base_prefix; print(sys.prefix)')
        if not prefix or Path(prefix.strip()).resolve() != data.parent.parent:
            raise ValueError('Expected the dedicated ~/substancenet-parquet virtual environment.')
        subprocess.run([str(data), '-IB', '-m', 'pip', '--require-virtualenv', '--disable-pip-version-check',
                        'install', '--no-cache-dir', '--only-binary=:all:', *missing], check=True)
    packages = []
    if not features['FileGDB'] and python == SYSTEM:
        packages.append('python3-gdal')
    if any(not features[name + ' preview'] for name in DRIVERS):
        packages.append('gdal-bin')
    if packages:
        # Run only the distribution package manager as administrator.
        apt = ['/usr/bin/apt-get', 'install', '--no-install-recommends', '--no-remove', '-y', *packages]
        prefix = [] if os.geteuid() == 0 else ['/usr/bin/sudo', '--']
        if apply and system_gdal and all(shutil.which(name) for name in [*prefix[:1], apt[0]]):
            try:
                subprocess.run(prefix + apt, check=True)
            except subprocess.CalledProcessError:
                print('GDAL installation failed. Run as an administrator:', ' '.join(apt))
        else:
            print('Administrator command:', ' '.join(apt))
    if apply:
        features, python = inspect_readers(data)
    for feature, ready in features.items():
        print(('Available: ' if ready else 'Unavailable: ') + feature)
    if not features['FileGDB'] and python == data:
        print(f'The existing osgeo package in {data.parent.parent} takes precedence. Check that package.')
    return all(features.values())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--apply', action='store_true', help='install missing preview wheels in the Parquet environment')
    cli.add_argument('--system-gdal', action='store_true', help='also request missing GDAL packages through apt')
    args = cli.parse_args()
    if args.system_gdal and not args.apply:
        cli.error('Use --system-gdal with --apply.')
    try:
        return 0 if install_readers(Path.home(), apply=args.apply, system_gdal=args.system_gdal) else 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        cli.exit(1, f'Reader setup stopped. {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
