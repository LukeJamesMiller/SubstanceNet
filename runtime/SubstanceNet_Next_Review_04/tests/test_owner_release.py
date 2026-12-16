"""Offline counterexamples for the five-cycle owner release boundary."""
from pathlib import Path
import tempfile
import unittest

from next_agent.problems import LIMIT, ProblemDeferred, Problems


class OwnerRelease(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/'book.json'
        self.book=Problems(self.path)
        self.scope=self.book.register('family','reviewed defect',['first'])
        self.other=self.book.register('family','second defect',['second'])
        self.defer(self.scope,'Q-056')
        self.defer(self.other,'Q-057')

    def defer(self,scope,question,revision='initial',baseline=''):
        for i in range(LIMIT):
            a=self.book.begin(scope,question+str(i),'repair test')
            self.book.finish(scope,a['id'],result='failure',evidence=['receipt'])
        self.book.question(scope,question,baseline,revision)

    def test_negative_ambiguous_or_misdirected_answers_keep_full_history(self):
        old=self.path.read_bytes()
        for msg in ('No.', 'Keep this problem deferred.', 'Please do not retry.',
                    'What failed?', 'I need to review the evidence first.',
                    'Continue?', 'Authorize another five attempts?', 'Retry only if funding changes.',
                    'Do not resume.', 'Please continue '+self.other, 'Resume Q-057',
                    'Yes. Continue. Actually, stop.', 'Pending', 'Provide a resolution or correction'):
            with self.subTest(msg=msg):
                self.assertEqual(self.book.apply_owner({'Q-056':msg},'','edited'),[])
                self.assertEqual(self.path.read_bytes(),old)
        with self.assertRaises(ProblemDeferred):
            self.book.begin(self.scope,'another','test')

    def test_explicit_answers_only_release_the_answered_scope(self):
        for answer in ('Authorize another five attempts', 'Authorize another 5 attempts.',
                       'Yes. Continue.', 'please retry', 'Resume Q-056',
                       'Please continue problem '+self.scope+'.'):
            with self.subTest(answer=answer):
                book=Problems(self.path)
                old=self.path.read_bytes()
                self.assertEqual(book.apply_owner({'Q-056':answer},'','r2'),[self.scope])
                reopened=Problems(self.path)
                p=reopened.get(self.scope)
                self.assertEqual((p['state'],p['failures'],len(p['attempts']),len(p['grants'])),
                                 ('open',0,LIMIT,1))
                self.assertEqual(reopened.excluded_tables(),['second'])
                self.path.write_bytes(old)

    def test_old_answer_and_observed_instruction_are_not_reissued_by_edits(self):
        scope=self.book.register('family','previous',['third'])
        self.defer(scope,'Q-058',baseline='Continue.')
        cmd='continue '+scope
        for instruction,revision in [(cmd,'initial'), ('Review storage.\n'+cmd,'updated')]:
            self.assertEqual(self.book.apply_owner({'Q-058':'Continue.'},instruction,revision),[])
            self.book=Problems(self.path)

    def test_instructions_require_exact_scope_and_exclude_examples_and_questions(self):
        cmd='continue '+self.scope
        for text in ('Do not '+cmd, cmd+'?', cmd+'-wrong',cmd+' if authorized.',
                     '<!--\n'+cmd+'\n-->', '```bash\n'+cmd+'\n```', '~~~\n'+cmd+'\n~~~'):
            self.assertEqual(self.book.apply_owner({},text,'changed'),[])
        self.assertEqual(self.book.apply_owner({},'Review other work; please continue problem '+self.scope+'!', 'r2'),[self.scope])
        self.assertEqual(self.book.get(self.other)['state'],'deferred')

    def test_consumed_direction_cannot_repeat_after_restart_or_unrelated_edit(self):
        cmd='continue '+self.scope
        self.assertEqual(self.book.apply_owner({},cmd,'grant'),[self.scope])
        self.defer(self.scope,'Q-060','new-window')
        for text in (cmd,cmd+'\nOther edit.', 'Please continue problem '+self.scope.upper()+'!'):
            self.assertEqual(Problems(self.path).apply_owner({},text,'later'),[])
        self.assertEqual(Problems(self.path).apply_owner({},'retry Q-060','fresh'),[self.scope])
        p=Problems(self.path).get(self.scope)
        self.assertEqual((len(p['attempts']),len(p['grants'])),(2*LIMIT,2))

    def test_owner_can_withdraw_then_reissue_exact_problem_command(self):
        cmd='retry '+self.scope
        self.assertEqual(self.book.apply_owner({},cmd,'original'),[self.scope])
        self.defer(self.scope,'Q-060','new-window')
        self.assertEqual(self.book.apply_owner({},cmd,'unrelated-change'),[])
        self.assertEqual(self.book.apply_owner({},'','withdrawal'),[])
        self.assertEqual(Problems(self.path).apply_owner({},cmd,'reissue'),[self.scope])


if __name__=='__main__':
    unittest.main()
