"""Verify private artifacts and emit a collision-checked row 45 manifest merge preview to stdout."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUNDLE = HERE / 'candidate'
ROW_MANIFEST = 'snapshots/first-2025-12/row_45/manifest.json'


def digest(path):
    """Return the exact payload hash."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    """Verify inputs and preview a compatible manifest without mutation or uploads."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    repository = parser.parse_args().repository
    private_manifest = BUNDLE / 'candidate-manifest.json'
    candidate = json.loads(private_manifest.read_text())
    files = candidate['files']
    manifest = json.loads((repository / ROW_MANIFEST).read_text())
    assert candidate['snapshot'] == manifest['snapshot'] and candidate['end_month'] == manifest['end_month']
    assert set(files) == {item.name for item in BUNDLE.iterdir() if item != private_manifest}
    assert len(files) == 20 and len(candidate['products']) == 4
    for filename, expected in files.items():
        assert filename == Path(filename).name
        assert digest(BUNDLE / filename) == expected
        assert filename not in manifest['files'] or manifest['files'][filename] == expected
    for filename, expected in candidate['programs'].items():
        assert digest(HERE / filename) == expected
    for filename, expected in candidate['providence_existing']['hashes'].items():
        assert manifest['files'][filename] == expected
    for product in candidate['products']:
        sidecar = json.loads((BUNDLE / product['sidecar']).read_bytes())
        terms = sidecar['terms_file']
        assert digest(repository / terms['path']) == terms['sha256']
        assert product['source_sha256'] == files[product['original']] == sidecar['sha256']
    manifest['files'].update(files)
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
