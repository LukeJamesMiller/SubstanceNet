from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from next_agent.supervisor import Service


class FormatTools(unittest.TestCase):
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
