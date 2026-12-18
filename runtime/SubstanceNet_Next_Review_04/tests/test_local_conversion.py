"""Exercise the launch and reporting paths without network, credentials or spending."""
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from next_agent import supervisor
from next_agent.state import read, write


def returned():
    return dict(state='returned', receipt='sensitive-local-path', returncode=0, invocation=dict(
        validated_tables=23, recovered_tables=1, held_tables=0, failed_tables=0,
        quality=dict(outputs=24, pilots=1, spot_checks=2, mismatches=0, source_values_checked=18),
        drain=dict(families=1, eligible=23, family_results=[{'family':'private-name'}]),
        source_map=dict(elapsed_seconds=.4, changed_tasks=24),
        timing=dict(startup_seconds=1, elapsed_seconds=8, worker_seconds=45, input_seconds=18)))


class LocalConversion(TestCase):
    def test_no_ledger_or_model_on_convert(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = root/'ledger'
            ledger.write_bytes(b'prior charges')
            state, task = root/'state', root/'task'
            probe = dict(paths=dict(spending_ledger=dict(path=ledger)), run_id='retained')
            write(state/'parquet-master/latest.json', dict(run_id='retained'))
            write(state/'parquet-master/stop.json', {})
            service, legacy, stream = Mock(), Mock(), StringIO()
            service.conversion.result.return_value = returned()
            args = SimpleNamespace(command='convert', workers=8)
            paths = root, root, state, root/'work', task, probe
            with patch.object(supervisor.production,'load_paths',return_value=paths), \
                    patch.object(supervisor.production,'owner_lock',return_value=nullcontext()), \
                    patch.object(supervisor,'coordinator_live',return_value=(None,{})), \
                    patch.object(supervisor,'Service',return_value=service), \
                    patch.dict('sys.modules',{'substancenet_census_closeout':Mock(),
                                             'substancenet_master':Mock()}), \
                    patch.object(supervisor,'LedgerGateway') as ledger_gateway, \
                    patch.object(supervisor,'ResponsesBackend') as backend, redirect_stdout(stream):
                self.assertEqual(supervisor.launch(root, root, state, args, legacy), 0)
            backend.assert_not_called()
            ledger_gateway.assert_not_called()
            service.start_conversion.assert_called_once()
            self.assertEqual(service.start_conversion.call_args.args, ([], []))
            self.assertEqual(service.start_conversion.call_args.kwargs['workers'], 8)
            self.assertEqual(service.model_state, 'conversion_returned')
            self.assertEqual(ledger.read_bytes(), b'prior charges')
            controller = read(task/'next-agent/controller.json')
            self.assertEqual((controller['run_id'],controller['mode']), ('retained','deterministic'))
            self.assertIn('0 model requests', stream.getvalue())
            self.assertIn('2 spot checks', stream.getvalue())

    def test_held_and_unbound_work_is_visible_without_printing_selectors(self):
        for key in ('pilot_deferred','resource_deferred','ambiguous','missing_binding','no_reader'):
            record = returned()
            record['invocation']['drain'][key] = 3
            stream = StringIO()
            with redirect_stdout(stream):
                self.assertEqual(supervisor.local_conversion_report(record),'conversion_attention')
            cohort = supervisor.conversion_summary(record)
            self.assertEqual(cohort['drain'][key],3)
            report = supervisor.Service.cohort_report(dict(latest_cohort=cohort))
            self.assertIn('2 spot checks',report)
            for sensitive in ('private-name','sensitive-local-path'):
                self.assertNotIn(sensitive,stream.getvalue()+report)
