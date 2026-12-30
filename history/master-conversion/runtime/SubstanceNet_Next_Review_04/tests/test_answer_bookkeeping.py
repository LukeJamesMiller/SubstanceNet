"""Question publication against temporary repositories. No live service or provider."""
from contextlib import nullcontext
import os
from pathlib import Path
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from next_agent.supervisor import Service
from next_agent.state import write
from substancenet_census_controls import (
    CensusControls, QUESTION_START, QUESTION_END, update_local_controls,
)
from substancenet_census_publication import CensusPublication

WAITING = '**Status:** awaiting owner'
ANSWERED = '**Status:** answered; awaiting application'
ACK = '**Status:** answered; acknowledged'


def queue(value=''):
    return ('# Owner notes\n## Q-043 (ruled)\n**Answer:** Preserved\n' + QUESTION_START
            + '\n## Operational questions\n### Q-045 — Original owner wording\n\n'
            + WAITING + '\n\nKeep [this link](ruling.md).\n\n**Answer:** ' + value
            + '\n\n' + QUESTION_END + '\nFooter\n')


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.PIPE).decode()


class Bookkeeping(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        env = patch.dict(os.environ, {'PATH': os.environ['PATH'], 'HOME': str(root),
                                      'GIT_CONFIG_NOSYSTEM': '1', 'GIT_ALLOW_PROTOCOL': 'file'}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.repo, self.state = root / 'work', root / 'state'
        self.repo.mkdir()
        self.state.mkdir()
        self.controls = CensusControls(self.repo, self.state, master_questions=True)

    def test_one_field_only_and_idempotent(self):
        answer = 'Keep the original.\nUse the manifest.\n**Status:** quoted by owner'
        for field in ['**Answer:**', '**Owner answer:**', '**Decision:**', 'Answer:']:
            doc = queue(answer).replace('**Answer:** Keep', field + ' Keep').replace('\n', '\r\n')
            expected = doc.replace(WAITING, ANSWERED)
            self.assertEqual(self.controls.render_questions(doc), expected)
            self.assertEqual(self.controls.render_questions(expected), expected)

    def test_placeholders_examples_and_archived_rulings(self):
        for value in ['', 'pending', 'awaiting owner', '(enter answer here)',
                      '\n```md\n### Q-099\n**Answer:** Yes\n```', '<!-- owner note -->']:
            self.assertEqual(self.controls.render_questions(queue(value)), queue(value))
        for status in ['resolved', 'ruled by owner']:
            doc = queue('Keep it.').replace('awaiting owner', status)
            self.assertEqual(self.controls.render_questions(doc), doc)
        for broken in [queue().replace(QUESTION_END, ''), queue() + QUESTION_START,
                       queue().replace(QUESTION_END, '### Q-045 — Duplicate\n' + QUESTION_END)]:
            with self.assertRaises(ValueError):
                self.controls.render_questions(broken)

    def test_private_answer_never_copied_to_new_or_existing_section(self):
        self.controls.question('k', 'New question', 'Published detail')
        update_local_controls(self.state, answer=('Q-045', 'Private shell wording'))
        self.controls.poll()
        self.controls.acknowledge_applied()
        new = self.controls.render_questions('# Owner queue\n')
        self.assertIn(ACK, new)
        self.assertNotIn('Private shell wording', new)
        doc = queue('Original public decision')
        self.assertEqual(self.controls.render_questions(doc), doc.replace(WAITING, ACK))

    def working_service(self):
        repo = self.repo
        git(repo, 'init', '-q', '-b', 'main')
        git(repo, 'config', 'user.name', 'Fixture')
        git(repo, 'config', 'user.email', 'fixture@example.invalid')
        self.controls.question('k', 'Stored title', 'Stored detail')
        self.path = repo / 'QUESTIONS.md'
        self.path.write_text(queue())
        git(repo, 'add', 'QUESTIONS.md')
        git(repo, 'commit', '-qm', 'Initial queue')
        git(repo, 'init', '--bare', '-q', '-b', 'main', '../remote.git')
        git(repo, 'remote', 'add', 'origin', str(repo.parent / 'remote.git'))
        git(repo, 'push', '-qu', 'origin', 'main')
        s = Service.__new__(Service)
        s.repository, s.state, s.directory = repo, self.state, self.state
        s.question_dirty = self.state / 'questions-pending.json'
        s.controls, s.gateway = self.controls, None
        s.mutex, s.publication_lock = threading.RLock(), threading.RLock()
        s.probe = {'snapshot': 'fixture'}
        s.safe, s.log = str, lambda *a, **kw: None
        s.legacy = SimpleNamespace(requested_controls=lambda *args: {'controls': {'action': 'stop'}})
        s.publisher = CensusPublication(repo, self.state, s.log, 'fixture')
        s.publisher.owner_controls = s.controls
        s.publisher.authenticated = lambda: nullcontext({})
        s.publisher.refresh_controls = lambda: None
        self.report = dict(settings={}, state='stopped', observed_utc='2026-12-16T09:00:00+00:00',
                           repair_activity='none', resources={})
        return s

    def test_shell_answer_marks_pending_retries_and_never_marks_resolved(self):
        service = self.working_service()
        self.controls.question('older', 'Unpublished old question', 'Do not resurrect on answer')
        update_local_controls(self.state, answer=('Q-045', 'Private instructions'))
        service.refresh_controls()
        self.assertTrue(service.question_dirty.exists())
        with patch.object(service.publisher, 'push', return_value={'state': 'pending'}):
            service.publish_status(self.report)
        self.assertTrue(service.question_dirty.exists())
        service.publish_status(self.report)
        self.assertFalse(service.question_dirty.exists(), service.publication_issue)
        self.assertEqual(git(self.repo, 'show', 'origin/main:QUESTIONS.md'), queue().replace(WAITING, ACK))
        self.assertFalse(service.prepare_questions(include_new=False))
        self.assertEqual(service.settings, {'action': 'stop'})
        self.assertNotIn('Private instructions', git(self.repo, 'log', '-p', 'origin/main'))

    def test_question_marker_failure_still_applies_owner_stop(self):
        service = self.working_service()
        update_local_controls(self.state, answer=('Q-045', 'Keep working copies'))
        with patch('next_agent.supervisor.write', side_effect=OSError('read-only marker')):
            service.refresh_controls()
        self.assertEqual(service.settings['action'], 'stop')
        self.assertIn('read-only marker', service.control_issue)
        service.publish_status(self.report)
        self.assertEqual(git(self.repo, 'show', 'origin/main:QUESTIONS.md'), queue().replace(WAITING, ACK))

    def test_comment_and_fenced_example_are_also_ignored_by_the_poller(self):
        service = self.working_service()
        self.path.write_text(queue('<!-- example -->\n```md\n### Q-099\n**Answer:** Yes\n```'))
        git(self.repo, 'commit', '-qam', 'Add example')
        git(self.repo, 'push', 'origin', 'main')
        service.refresh_controls()
        self.assertNotIn('Q-045', self.controls._answers)
        self.assertNotIn('Q-099', self.controls._answers)
        self.assertTrue(self.controls.has_pending_questions)
        self.assertFalse(service.prepare_questions())

    def test_answer_changed_during_resolution_requires_fresh_review(self):
        service = self.working_service()
        update_local_controls(self.state, answer=('Q-045', 'First choice'))
        service.refresh_controls()
        update_local_controls(self.state, answer=('Q-045', 'Revised choice'))
        with self.assertRaisesRegex(ValueError, 'answer changed'):
            service.resolve_question(dict(identifier='Q-045', resolution='Applied first choice'))
        self.assertEqual(self.path.read_text(), queue())
        self.assertFalse(self.controls._questions['k']['resolution'])

    def test_new_question_and_existing_answer_share_a_publication(self):
        service = self.working_service()
        self.controls.question('new', 'Next question', 'Keep working independently')
        write(service.question_dirty, {'updated_utc': 'new question'})
        update_local_controls(self.state, answer=('Q-045', 'Private wording'))
        service.refresh_controls()
        service.publish_status(self.report)
        doc = git(self.repo, 'show', 'origin/main:QUESTIONS.md')
        self.assertIn(ACK, doc)
        self.assertEqual(doc.count('### Q-046'), 1)
        self.assertIn('Next question', doc)
        self.assertNotIn('Private wording', doc)
        self.assertIn(WAITING, doc)
        self.assertFalse(service.prepare_questions())

    def test_newer_remote_answer_then_edit_after_explicit_resolution(self):
        service = self.working_service()
        other = self.repo.parent / 'other'
        git(self.repo, 'clone', '-q', '../remote.git', str(other))
        def edit(text):
            (other / 'QUESTIONS.md').write_text(text)
            git(other, '-c', 'user.email=fixture@example.invalid', '-c', 'user.name=Fixture',
                'commit', '-qam', 'Owner answer')
            git(other, 'push', 'origin', 'main')
            git(self.repo, 'fetch', 'origin', 'main')
        edit(queue('First answer'))
        self.controls.poll()  # An earlier reader already saw the new answer.
        self.assertFalse(service.question_dirty.exists())
        service.publish_status(self.report)
        self.assertEqual(git(self.repo, 'show', 'origin/main:QUESTIONS.md'),
                         queue('First answer').replace(WAITING, ANSWERED), service.publication_issue)
        result = service.resolve_question(dict(identifier='Q-045', resolution='Applied with evidence'))
        self.assertEqual(result['state'], 'published')
        git(other, 'pull', '--ff-only')
        resolved = (other / 'QUESTIONS.md').read_text()
        self.assertIn('**Status:** resolved', resolved)
        edit(resolved.replace('First answer', 'Changed decision'))
        service.refresh_controls()
        service.publish_status(self.report)
        updated = git(self.repo, 'show', 'origin/main:QUESTIONS.md')
        self.assertEqual(updated, resolved.replace('First answer', 'Changed decision')
                         .replace('**Status:** resolved', ACK))
        self.assertFalse(self.controls._questions['k']['resolution'])

    def test_uncommitted_owner_edit_and_newer_pending_marker_survive(self):
        service = self.working_service()
        update_local_controls(self.state, answer=('Q-045', 'Private answer'))
        service.refresh_controls()
        self.path.write_text(queue('Uncommitted wording'))
        service.publish_status(self.report)
        self.assertEqual(self.path.read_text(), queue('Uncommitted wording'))
        self.assertTrue(service.question_dirty.exists())
        self.assertEqual(git(self.repo, 'show', 'origin/main:QUESTIONS.md'), queue())
        self.path.write_text(queue())
        def publish(*args):
            write(service.question_dirty, {'updated_utc': 'newer'})
            return {'state': 'published'}
        service.publish_files = publish
        service.publish_status(self.report)
        self.assertTrue(service.question_dirty.exists())


if __name__ == '__main__':
    unittest.main()
