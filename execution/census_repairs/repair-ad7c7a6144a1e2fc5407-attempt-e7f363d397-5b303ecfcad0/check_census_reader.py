import json
from pathlib import Path
import unittest

import substancenet_census_worker_acs_archives as acs


class RetainedACS(unittest.TestCase):
    def test_remote_descriptors(self):
        root = Path('/home/substancenet/SubstanceNet/snapshots/first-2025-12/row_47')
        assets, docs, tables = {}, {}, []
        for name in acs.TEXT:
            ref = name + '.sidecar.json'
            doc = json.loads((root / ref).read_text())
            assets[name] = dict(path=name, sha256=doc['sha256'])
            docs[ref] = doc, ref
        name = acs.SEQUENCE
        ref = name + '.reassembly.json'
        doc = json.loads((root / ref).read_text())
        assets[name] = dict(path=name, sha256=doc['sha256'])
        p = doc['profile']
        canonical = p['auxiliary_comparison']['canonical_member']
        national = canonical.replace('m20165wy', 'm20165us')
        size = p['member_bytes'][canonical]
        doc['profile'] = dict(p, member_bytes={canonical: size, national: size}, members_screened=3)
        docs[ref] = doc, ref
        layout = dict(schema_id='margin', fields=['LOGRECNO', 'B01001_001'])
        links = {canonical: (doc['sha256'], size, 1229, layout, 'receipt')}

        def run():
            tables.clear()
            acs.bind(assets, docs, None, {}, lambda fields, ref, **kw: fields,
                     lambda asset, fields, doc, ref, **kw: tables.append((asset['path'], fields, kw)), links)

        run()
        self.assertEqual([t[0] for t in tables], [*acs.TEXT, name])
        self.assertIn('GEO_ID', tables[1][1])
        self.assertEqual(tables[1][2]['count'], 616690)
        self.assertIs(tables[2][1], layout)
        partitions = tables[2][2]['native_partitions']
        self.assertEqual(len(partitions), 3)
        self.assertIsNone(partitions[1]['row_count'])
        self.assertEqual(partitions[2]['duplicate_of'], canonical)
        links.clear()
        assets[acs.TEXT[0]]['sha256'] = 'mismatch'
        run()
        self.assertEqual([t[0] for t in tables], [acs.TEXT[1]])


if __name__ == '__main__':
    unittest.main()
