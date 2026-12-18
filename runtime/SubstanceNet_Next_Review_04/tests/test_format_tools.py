from pathlib import Path
import json
import shutil
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from next_agent.supervisor import Service


class FormatTools(unittest.TestCase):
    def test_repair_agent_can_inspect_but_cannot_queue(self):
        from next_agent.agent import Runtime, Session
        from next_agent.demo import ScriptedModel
        from next_agent.supervisor import CONTINUATION, ASSIGNMENT
        import substancenet_master_inspect
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            repo = home / 'SubstanceNet'
            snapshots = repo / 'snapshots'
            snapshots.mkdir(parents=True)
            exe = home / 'substancenet-parquet/bin/python'
            exe.parent.mkdir(parents=True)
            exe.symlink_to(sys.executable)
            shutil.copy(substancenet_master_inspect.__file__, repo)
            source = snapshots / 'source.tab'
            source.write_text('id\tname\n005\tZapata\n')
            s = Service.__new__(Service)
            s.repository, s.work, s.safe = repo, home / 'work', str
            with patch.object(Path,'home',return_value=home), Runtime(
                    home / 'state', repo, 'Use the retained file.', ScriptedModel({}),
                    supervisor_prompt=CONTINUATION, domain_tools=s.domain_tools()) as runtime:
                supervisor = Session(runtime, 'supervisor', ASSIGNMENT)
                worker = Session(runtime, 'repair-file', 'Fix the TAB reader.', role='repair')
                self.assertIn('inspect_source', worker.developer_prompt())
                for session in (worker, supervisor):
                    result = session.call_tool(dict(name='inspect_source',call_id='read',
                        arguments=json.dumps(dict(path=str(source), member=None, limit=2))))
                    self.assertEqual(result['sample']['format'],'delimited')
                    self.assertIn('005',json.dumps(result['sample']))
                for name in ('start_conversion','format_coverage','resume_conversion'):
                    with self.assertRaisesRegex(ValueError,'not available to this role'):
                        worker.call_tool(dict(name=name,call_id='denied',arguments='{}'))

    def test_active_tool_schema_and_read_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo=Path(tmp)
            s=Service.__new__(Service)
            s.repository=repo
            s.work=repo/'work'
            s.safe=lambda value:value
            tools={item['name']:(item,call) for item,call in s.domain_tools()}
            self.assertIn('format_coverage',tools)
            spec,call=tools['inspect_source']
            self.assertTrue(spec['strict'])
            self.assertEqual(set(spec['parameters']['required']),{'path','member','limit'})
            path=repo/'snapshots'/'local'
            path.parent.mkdir()
            path.write_text('test')
            other=repo/'elsewhere'
            other.write_text('private')
            (path.parent/'escape').symlink_to(other)
            with patch('next_agent.supervisor.subprocess.run',return_value=SimpleNamespace(
                    returncode=0,stdout='{"format":"zip"}')) as child:
                for bad in (other,path.parent/'escape'):
                    with self.assertRaises(ValueError):
                        call(None,None,dict(path=str(bad),member=None,limit=1))
                child.assert_not_called()
                self.assertEqual(call(None,None,dict(path=str(path),member='sub.zip!table.csv',limit=1))['sample']['format'],'zip')
                self.assertIn('--member=sub.zip!table.csv',child.call_args.args[0])
                self.assertNotIn('OPENAI_API_KEY',child.call_args.kwargs['env'])
