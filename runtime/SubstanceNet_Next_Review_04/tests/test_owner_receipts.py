"""Offline shell, monitor, and supervisor receipt tests. No controller launch."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from next_agent import owner
from next_agent.state import key, read
from substancenet_census_controls import update_local_controls
import test_answer_bookkeeping as fixture


class OwnerReceipts(unittest.TestCase):
    def setUp(self):
        case=fixture.Bookkeeping()
        self.addCleanup(case.doCleanups)
        case.setUp()
        self.service=case.working_service()
        self.service.directions={}
        self.service.safe=str
        self.local=case.state/'census/owner-controls.json'
        self.review=case.state/'census/instructions-applied.json'
        self.report=case.report

    def submit(self,*args):
        out=StringIO()
        with redirect_stdout(out):
            rc=owner.main(['--repo',str(self.service.repository),'--state-dir',str(self.service.state),*args])
        self.assertEqual(rc,0)
        receipt=read(self.local)['revision'][:12]
        self.assertIn(receipt,out.getvalue())
        self.assertIn('Awaiting controller poll',out.getvalue())
        self.assertNotIn('applied',out.getvalue().lower())
        return receipt

    def poll(self):
        out=StringIO()
        with redirect_stdout(out):
            self.service.refresh_controls()
        self.assertFalse(self.service.control_issue,self.service.control_issue)
        return out.getvalue()

    def session(self):
        digest=key(json.dumps(self.service.owner_directions(),sort_keys=True,ensure_ascii=False))
        return SimpleNamespace(role='supervisor',state={'owner_directions_revision':digest})

    def reply(self,session,note='Checking after the current batch.'):
        handler=next(f for schema,f in self.service.domain_tools() if schema['name']=='acknowledge_direction')
        out=StringIO()
        with redirect_stdout(out):
            result=handler(session,'fixture',{'note':note})
        return result['reviewed'],out.getvalue()

    def test_two_pending_messages_then_newest_after_review_and_clear(self):
        one=self.submit('instruct','Check storage first.')
        two=self.submit('instruct','Review workers first instead.')
        readout=self.poll()
        self.assertIn(one,readout)
        self.assertIn(two,readout)
        current=self.service.directions['current_instructions']
        self.assertLess(current.index('Check storage'),current.index('Review workers'))
        self.assertIn('Newer directions supersede',current)
        self.assertNotIn('Check storage',self.service.controls.poll()['active_instructions'])
        self.assertFalse(self.review.exists())
        self.assertFalse(self.poll())
        ok,response=self.reply(self.session())
        self.assertTrue(ok)
        self.assertIn('Checking after the current batch.',response)
        self.assertIn(self.service.directions['revision'][:12],response)
        self.assertEqual(read(self.review)['state'],'reviewed')
        self.submit('instruct','Next assignment.')
        self.poll()
        current=self.service.directions['current_instructions']
        self.assertNotIn('storage',current)
        self.assertNotIn('workers',current)
        self.assertIn('Next assignment.',current)
        self.submit('instruct','')
        self.poll()
        self.assertNotIn('Next assignment.',self.service.directions['current_instructions'])

    def test_answer_ids_and_private_prose_stay_out_of_public_documents(self):
        one=self.submit('instruct','Check my private volume.')
        two=self.submit('answer','Q-045','Private answer.')
        out=self.poll()
        self.assertIn(one,out)
        self.assertIn(two,out)
        self.assertIn('Q-045',out)
        self.assertNotIn('Private answer.',out)
        self.assertTrue(self.reply(self.session(),'Private supervisor reply.')[0])
        self.service.publish_status(self.report)
        self.assertFalse(self.service.publication_issue)
        public=fixture.git(self.service.repository,'log','-p','origin/main')
        for value in ('private volume','Private answer','Private supervisor reply',one,two):
            self.assertNotIn(value,public)
        self.assertIn(fixture.ACK,public)

    def test_new_local_delivery_invalidates_unseen_and_stale_reviews(self):
        self.submit('instruct','First owner direction.')
        self.poll()
        original=self.session()
        self.submit('instruct','Second owner direction.')
        self.assertEqual(self.reply(original),(False,''))
        self.poll()
        self.assertEqual(self.reply(original),(False,''))
        self.assertFalse(self.review.exists())
        self.assertTrue(self.reply(self.session())[0])
        last=self.session()
        self.submit('instruct','Second owner direction.')
        self.poll()
        self.assertEqual(self.reply(last),(False,''))
        self.assertTrue(self.reply(self.session())[0])

    def test_remote_answer_changed_between_context_and_review(self):
        self.submit('instruct','Review decisions.')
        self.poll()
        original=self.session()
        repo=self.service.repository
        (repo/'QUESTIONS.md').write_text(fixture.queue('Updated decision.'))
        fixture.git(repo,'commit','-qam','Revised owner decision')
        fixture.git(repo,'push','origin','main')
        self.assertEqual(self.reply(original),(False,''))
        self.assertFalse(self.review.exists())
        self.poll()
        self.assertTrue(self.reply(self.session())[0])

    def test_after_review_an_answer_does_not_resurrect_old_instructions(self):
        self.submit('instruct','Prior instruction.')
        self.poll()
        self.assertTrue(self.reply(self.session())[0])
        self.submit('answer','Q-045','Private answer.')
        self.submit('instruct','Latest instruction.')
        self.poll()
        self.assertNotIn('Prior instruction.',self.service.directions['current_instructions'])
        self.assertEqual(self.service.controls._answers['Q-045'],'Private answer.')

    def test_keyed_answers_survive_and_clear_all_removes_pending_prose(self):
        self.submit('instruct','Earlier request.')
        self.submit('answer','Q-045','Keep answer one.')
        self.submit('instruct','Later request.')
        self.submit('answer','Q-046','Keep answer two.')
        self.poll()
        self.assertEqual(self.service.controls._answers['Q-045'],'Keep answer one.')
        self.assertEqual(self.service.controls._answers['Q-046'],'Keep answer two.')
        self.assertIn('Earlier request.',self.service.directions['current_instructions'])
        update_local_controls(self.service.state,clear='all')
        self.poll()
        for field in ('instructions','earlier_instructions','instruction_revision','answer_revisions'):
            self.assertNotIn(field,read(self.local))
        self.assertFalse(read(self.local)['answers'])
        self.assertNotIn('Earlier request.',self.service.directions['current_instructions'])
