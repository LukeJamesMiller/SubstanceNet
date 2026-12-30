"""Test FCC observation and sidecar conversion through the production writer."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from test_fcc_bindings import table_for
import substancenet_master_data as data
import substancenet_master_fcc_pages as fcc
import substancenet_master_spot as spot



class PageConversion(TestCase):
    def setUp(self):
        from test_fcc_bindings import Bindings
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        example = Bindings()
        example.setUp()
        self.tar = self.base/'source.tar'
        self.sidecar = self.base/'source.json'
        doc = example.doc
        with tarfile.open(self.tar,'w') as archive:
            for i,item in enumerate(reversed(doc['pages'])):
                rows = [{':id':item[key], 'logrecno':f'{i:03d}'} for key in ('first_cursor','end_cursor')]
                content = json.dumps(rows).encode()
                raw = gzip.compress(content)
                item.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                            decoded_sha256=hashlib.sha256(content).hexdigest())
                item['response']['bytes'] = len(raw)
                member = tarfile.TarInfo(item['file'])
                member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))
        doc.update(file_bytes=self.tar.stat().st_size,sha256=data._file_digest(self.tar))
        self.sidecar.write_text(json.dumps(doc))
        self.b = example.b._replace(archive_size=doc['file_bytes'],archive_sha256=doc['sha256'],
            sidecar_sha256=data._file_digest(self.sidecar),sidecar_size=self.sidecar.stat().st_size)
        context = patch.dict(fcc.BINDINGS,{self.b.asset_id:self.b})
        context.start()
        self.addCleanup(context.stop)
        self.asset = dict(example.asset,evidence_reference='snapshots/first-2025-12/row_50/'+self.b.name,
                          size_bytes=doc['file_bytes'],sha256=doc['sha256'])
        self.store = Mock()
        self.store.file.return_value = self.sidecar
        self.store.cache.verification.return_value = None
        self.resolver = Mock()
        self.resolver.restore.return_value = self.tar

    def descriptor(self, identity=False):
        table = table_for(self.b,identity)
        schema = dict(row=50, schema_id=table['schema_id'], fields=[
            dict(position=0, field_id='field-zero', name='logrecno', data_type='number' if identity else None)])
        return fcc.describe(table,self.asset,schema,self.store,self.resolver)

    def build(self, descriptor):
        root = self.base/'work'
        result = data.build_table(descriptor,root,commit=False)
        receipt, manifest, _ = data._load_ready(root,result['ready_receipt'])
        spot.check_output(root,receipt,manifest,task=descriptor['table_id'],
                          asset=self.b.asset_id,row=50,sample=True)
        import pyarrow.parquet as pq
        physical = pq.read_table(root/manifest['data_files'][0]['relative_path'])
        return manifest,physical

    def test_out_of_order_members_and_page_boundaries(self):
        manifest, records = self.build(self.descriptor())
        self.assertEqual(records.num_rows,6)
        self.assertEqual(records.column(0).to_pylist(),list(range(1,7)))
        self.assertEqual(records.column(2).to_pylist(),['"002"']*2+['"001"']*2+['"000"']*2)
        self.assertEqual(manifest['record_identity']['nested_member_runs'][2],
                         [5,6,None,'partitions/p0001/pages/page-000001.json.gz'])

    def test_one_object_and_no_archive_request(self):
        manifest, records = self.build(self.descriptor(True))
        self.assertEqual((records.num_rows, records.num_columns),(1,4))
        self.assertEqual(manifest['descriptor']['artifact']['source_path'], self.b.sidecar)
        self.resolver.restore.assert_not_called()

    def test_wrong_page_digest_is_rejected(self):
        descriptor = self.descriptor()
        descriptor['metadata']['fcc_pages'][0]['sha256'] = '0'*64
        with self.assertRaisesRegex(data.MasterDataError,'page hash'):
            self.build(descriptor)
        self.assertFalse(list(self.base.rglob('READY.json')))
