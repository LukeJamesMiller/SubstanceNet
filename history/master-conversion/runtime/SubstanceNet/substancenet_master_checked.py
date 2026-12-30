"""Apply the same acceptance rules to live and interrupted worker outputs."""
from substancenet_master_data import MasterCommitCoordinator, MasterDataError
from substancenet_master_spot import check_output


class OutputMismatch(MasterDataError):
    """An output failed a check before it entered the active registry."""


class CheckedCoordinator(MasterCommitCoordinator):
    def __init__(self, output, journal, quality):
        super().__init__(output)
        self.journal = journal
        self.quality = quality
        self.check = None

    def accept(self, event, expected):
        self.check = event['task_id'], expected, event.get('rows')
        try:
            return self.commit(event['ready_receipt'])
        finally:
            self.check = None

    def _commit_loaded(self, loaded):
        receipt, manifest, _ = loaded
        recovery = self.check is None
        if recovery:
            family = self.root.name.removesuffix('-batch')
            task = manifest['descriptor']['table_id']
            prior = self.journal.get(family, task) or {}
            if prior.get('hold_kind') == 'quality_check' and prior.get('state') == 'held':
                raise OutputMismatch('Output remains on hold for review')
            expected = prior.get('batch_check') or {}
            rows = prior.get('rows') if prior.get('state') == 'output_written' else None
        else:
            task, expected, rows = self.check
        if expected or not recovery:
            try:
                if rows is not None and rows != manifest['row_count']:
                    raise ValueError('Worker record count differs')
                counts = check_output(self.root, receipt, manifest, task=task, asset=expected['asset'],
                                      row=expected['row'], sample=bool(expected.get('sample')))
            except (ValueError, KeyError, OSError, TypeError) as error:
                self.quality['mismatches'] += 1
                message = str(error) if isinstance(error, ValueError) else 'Incomplete output check'
                if recovery and prior.get('state') != 'validated':
                    self.journal.record(family, task, 'held', hold_kind='quality_check',
                                        batch_check=dict(expected, passed=False), message=message)
                raise OutputMismatch(message) from None
            self.quality['outputs'] += 1
            if expected.get('sample') in ('pilot', 'spot'):
                self.quality['pilots' if expected['sample'] == 'pilot' else 'spot_checks'] += 1
            for key, value in counts.items():
                self.quality[key] = self.quality.get(key, 0) + value
        committed = super()._commit_loaded(loaded)
        if recovery and prior.get('state') != 'validated':
            committed['recovered_descriptor'] = manifest['descriptor']
            committed['recovered_identity'] = manifest['record_identity']
            if expected:
                committed['batch_check'] = dict(expected, passed=True)
        return committed
