import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile

from substancenet_census_inventory import profile_source


class SplitPopulationTest(unittest.TestCase):
    def test_profile_and_resume_missing_part(self):
        with TemporaryDirectory() as root:
            root = Path(root)
            assets = []

            def add(name, fmt, role, size, local=True, digest='a'):
                assets.append(dict(path=name, format=fmt, role=role, size_bytes=size,
                                   asset_id=name, product_id='fixture', evidence_reference=name, sha256=digest, evidence=[name],
                                   local_path=str(root / name) if local else None))

            name = 'CC-EST2020-ALLDATA.csv'
            chunks = [b'FIPS,POP,FL', b'AG\n01001,0,S\n01003,,\n']
            add(name, 'csv', 'original', sum(map(len, chunks)), False)
            parts = []
            for i, data in enumerate(chunks):
                part = name + '.part00' + str(i + 1)
                (root / part).write_bytes(data)
                add(part, 'part', 'transport_part', len(data), digest=str(i))
                parts.append(dict(file_name=part, file_bytes=len(data), sha256=str(i)))
            sidecar = name + '.sidecar.json'
            raw = json.dumps(dict(ordered_parts=parts)).encode()
            (root / sidecar).write_bytes(raw)
            add(sidecar, 'json', 'metadata', len(raw))
            archive = 'PEP_2015_PEPAGESEX.zip'
            with zipfile.ZipFile(root / archive, 'w') as z:
                z.writestr('PEP_2015_PEPAGESEX.txt', 'Suggested Citation: publisher notes\n')
                z.writestr('PEP_2015_PEPAGESEX.csv', b'FIPS,COUNT\n01001,0\n')
            add(archive, 'zip', 'original', (root / archive).stat().st_size)
            rec = dict(row=2, assets=assets)
            result = profile_source(root, 'fixture', rec, root, {}, None, None)
            self.assertEqual(result['assets'][0]['profile_status'], 'native structure complete')
            self.assertEqual(result['assets'][-1]['profile_status'], 'native structure complete')
            self.assertEqual({field['name'] for field in result['fields']}, {'FIPS', 'POP', 'FLAG', 'COUNT'})
            (root / parts[1]['file_name']).unlink()
            result = profile_source(root, 'fixture', rec, root, {}, None, None)
            self.assertEqual(result['assets'][0]['profile_status'], 'native evidence pending')


if __name__ == '__main__':
    unittest.main()
