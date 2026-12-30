"""Verify the public ZIP, preserved local lines and stopped-workspace storage gate."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile
from types import SimpleNamespace
import json
import apply_acs as app


class Installer(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.archive = ZipFile(Path(__file__).resolve().parents[1] / 'SubstanceNet_Agent_ACS.zip')
        self.addCleanup(self.archive.close)
        self.raw = self.archive.read(app.MANIFEST)
        self.manifest = json.loads(self.raw)
        self.master = self.home/app.STATE/'parquet-master'
        self.task = self.master/app.TASK
        self.work = self.home/'production/parquet-master'/app.TASK
        self.work.mkdir(parents=True)
        self.task.mkdir(parents=True)
        self.receipt = dict(task_key=app.TASK,work_directory=str(self.work),task_directory=str(self.task),
                            input_revision=app.FROZEN)
        self.save()
        self.marker = self.master/'stop.json'
        for file in (self.marker, self.work/'.parallel-coordinator.lock',
                     self.master.parent/'supervisor.lock', self.task/'next-agent/controller.lock'):
            file.parent.mkdir(exist_ok=True,parents=True)
            file.touch()
        self.mount = self.work/'private-staging/home-output'
        self.mount.mkdir(parents=True)

    def save(self):
        (self.master/'latest.json').write_text(json.dumps(self.receipt))

    def test_published_sources_match_manifest(self):
        for key, spec in self.manifest['files'].items():
            data = self.archive.read(key)
            self.assertEqual(app.digest(data),spec['after'])
            self.assertEqual(app.replacement(self.archive,key,spec,data),data)
            with self.assertRaises(ValueError):
                app.replacement(self.archive,key,spec,data+b'# unexpected local edit\n')

    def test_preserves_opaque_lines(self):
        key = app.BATCH
        source = b'head\nprivate local code\nmiddle\n'
        new = source+b'addition\n'
        merge = dict(preserve_lines=[2], edits=[dict(start=3,stop=3,insert=['addition\n'])])
        merge.update(before=app.reviewed_digest(source,merge), after=app.reviewed_digest(new,merge))
        spec = dict(self.manifest['files'][key], merged=merge)
        local = source.replace(b'private local code',b'# local value retained')
        self.assertEqual(app.replacement(self.archive,key,spec,local),local+b'addition\n')
        with self.assertRaises(ValueError):
            app.replacement(self.archive,key,spec,local.replace(b'middle',b'changed'))

    def test_mount_and_frozen_task_are_required(self):
        with patch.object(app,'release') as release:
            with self.assertRaises(ValueError):
                app.storage(self.home,self.marker,self.raw,True)
            self.receipt['input_revision']='unknown'
            self.save()
            with self.assertRaises(ValueError):
                app.storage(self.home,self.marker,self.raw,True)
            release.assert_not_called()

    def test_release_routes(self):
        actual = Path.stat
        def mounted(path,*args,**opts):
            if path == self.mount:
                return SimpleNamespace(st_dev=-1)
            return actual(path,*args,**opts)
        with app.stopped(self.home) as marker, patch.object(Path,'is_mount',return_value=True), \
                patch.object(Path,'stat',mounted), patch.object(app,'release') as release:
            app.storage(self.home,marker,self.raw,True)
            routes = release.call_args.args[3]
            self.assertEqual([r['year'] for r in routes],[2017,2018])
            self.assertEqual(sum(r['size'] for r in routes),13860957658)
            self.assertEqual(sum(len(r['parts']) for r in routes),8)
            self.assertEqual(release.call_args.kwargs,dict(apply=True))
