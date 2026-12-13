import tempfile
import unittest
from pathlib import Path

from substancenet_census_inventory import profile_source

PATCH = ('private-production/production-jobs/e9ec1268e482f85d/'
         '20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-ef9540453a0a/'
         'row46-incident-parser.patch')


class ParserProvenanceTest(unittest.TestCase):
    def test_profile(self):
        for patch, complete in ((PATCH, True), ('other/row46-incident-parser.patch', False)):
            with self.subTest(patch=patch), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                def asset(name, fmt, text):
                    local = root / Path(name).name
                    local.write_text(text)
                    return dict(asset_id=name, path=name, format=fmt, role='original',
                                local_path=str(local), product_id='test', size_bytes=local.stat().st_size,
                                evidence=[name], evidence_reference=name)
                record = dict(row=46, assets=[
                    asset(patch, 'patch', '--- a/collectors/derive_fbi_suspected_drugs.py\n+++ b/collectors/derive_fbi_suspected_drugs.py\n@@ -1 +1 @@\n-old\n+new\n'),
                    asset('native.csv', 'csv', 'id,unit,flag\n1,grams,S\n')])
                result = profile_source(root, 'fixture', record, root, {}, None, None)
                completion = result['evidence_completion']
                self.assertEqual(completion['version'], 'native-evidence-2')
                self.assertEqual(completion['complete'], complete)
                self.assertEqual(len(result['tables']), 1)
                self.assertEqual(len(result['fields']), 3)
                if complete:
                    self.assertEqual(result['assets'][0]['profile_status'], 'documentary evidence')
                    self.assertEqual(list(result['assets'][0]['native_structure']['evidence']), [PATCH])
                else:
                    self.assertEqual(completion['pending'][0]['path'], patch)
                    self.assertEqual(completion['pending'][0]['kind'], 'execution')


if __name__ == '__main__':
    unittest.main()
