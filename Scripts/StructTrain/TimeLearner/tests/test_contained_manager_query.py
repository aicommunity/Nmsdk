"""Bounded retries of an unavailable observation must never repeat an action."""
import subprocess
import unittest
from unittest.mock import patch
from .. import contained_process as cp
from ..native_evidence import EvidenceError

class ManagerQueryTest(unittest.TestCase):
    def test_two_transient_timeouts_preserve_the_real_third_reply(self):
        reply=subprocess.CompletedProcess([],0,'LoadState=loaded\nMainPID=123\nActiveState=active\n','')
        events=[]
        with patch.object(cp.subprocess,'run',side_effect=[subprocess.TimeoutExpired('show',15),
            subprocess.TimeoutExpired('show',15),reply]) as run,patch.object(cp.time,'sleep') as sleep:
            value=cp._show('timelearner-test.service',on_transient=events.append)
        self.assertEqual(value['MainPID'],'123')
        self.assertEqual([e['attempt'] for e in events],[1,2])
        self.assertTrue(all(e['scientific_verdict'] is None for e in events))
        self.assertEqual(run.call_count,3);self.assertEqual(sleep.call_count,2)
        for call in run.call_args_list:
            self.assertEqual(call.args[0][:3],['systemctl','--user','show'])
            self.assertEqual(call.kwargs['timeout'],15)

    def test_exhaustion_raises_and_never_invents_a_terminal_state(self):
        events=[]
        with patch.object(cp.subprocess,'run',side_effect=subprocess.TimeoutExpired('show',15)) as run,\
             patch.object(cp.time,'sleep') as sleep:
            with self.assertRaises(subprocess.TimeoutExpired):cp._show('timelearner-test.service',on_transient=events.append)
        self.assertEqual(run.call_count,3);self.assertEqual(sleep.call_count,2)
        self.assertEqual([e['attempt'] for e in events],[1,2,3])

    def test_manager_error_is_not_a_timeout_retry(self):
        with patch.object(cp.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','bus unavailable')) as run:
            with self.assertRaisesRegex(EvidenceError,'contained_manager_unavailable'):cp._show('timelearner-test.service')
        self.assertEqual(run.call_count,1)

    def test_not_found_is_returned_for_the_callers_kernel_group_check(self):
        with patch.object(cp.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'LoadState=not-found\n','')) as run:
            self.assertEqual(cp._show('timelearner-test.service'),{'LoadState':'not-found'})
        self.assertEqual(run.call_count,1)
