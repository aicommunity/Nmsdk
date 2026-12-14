"""Use retained handles; never cancel or replay Native after reader failure."""
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from main_evaluation_shutdown import drain_started_children


class Child:
    pid=123
    def __init__(self,states):self.states=iter(states)
    def poll(self):
        value=next(self.states)
        if isinstance(value,Exception):raise value
        return value
    def kill(self):raise AssertionError('must never kill')
    def terminate(self):raise AssertionError('must never terminate')


class Shutdown(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.folder=Path(t.name)
        self.state=dict(finished=False,complete=False,full_matrix_complete=False,native_finished=[],
                        current_native=dict(group=1,pid=123),error='reader failed')

    def item(self,child,name='result.json',raw='{}'):
        path=self.folder/name
        if raw is not None:path.write_text(raw)
        return dict(child=child,stdout=io.StringIO(),stderr=io.StringIO(),path=path)

    def check_incomplete(self):
        self.assertFalse(self.state['finished']);self.assertFalse(self.state['complete'])
        self.assertFalse(self.state['full_matrix_complete']);self.assertEqual(self.state['native_finished'],[])
        self.assertEqual(self.state['error'],'reader failed')

    def test_empty_drain_does_not_promote_failed_matrix(self):
        drain_started_children({},self.state,lambda:None);self.check_incomplete()
        self.assertTrue(self.state['started_children_closed_after_error'])

    def test_running_child_is_waited_and_original_handle_reaped(self):
        item=self.item(Child([None,None,0]));children={(1,'native'):item};waits=[]
        drain_started_children(children,self.state,lambda:None,sleep=waits.append)
        self.assertEqual(waits,[.25,.25]);self.assertEqual(children,{})
        self.assertTrue(item['stdout'].closed and item['stderr'].closed)
        self.assertIsNone(self.state['current_native']);self.check_incomplete()

    def test_missing_or_malformed_terminal_metadata_does_not_interrupt_drain(self):
        for raw in (None,'{'):
            state=dict(self.state);item=self.item(Child([1]),name='missing' if raw is None else 'broken',raw=raw)
            drain_started_children({(1,'native'):item},state,lambda:None)
            self.assertFalse(state['children_closed_after_error'][0]['terminal_metadata_readable'])
            self.assertEqual(state['children_closed_after_error'][0]['returncode'],1)

    def test_poll_failure_is_not_treated_as_termination(self):
        children={(1,'native'):self.item(Child([OSError('transient'),None,0]))};waits=[]
        drain_started_children(children,self.state,lambda:None,sleep=waits.append)
        self.assertEqual(len(waits),2);self.assertEqual(len(self.state['child_poll_errors_after_error']),1)
        self.assertEqual(len(self.state['children_closed_after_error']),1);self.check_incomplete()

    def test_failed_state_write_does_not_abandon_running_child(self):
        def broken():raise OSError('disk write failed')
        children={(1,'native'):self.item(Child([None,0]))}
        drain_started_children(children,self.state,broken,sleep=lambda _:None)
        self.assertEqual(children,{});self.assertIn('disk write failed',self.state['drain_state_write_error'])
        self.check_incomplete()

    def test_positive_child_report_does_not_promote_matrix(self):
        children={(1,'native'):self.item(Child([0]),raw=json.dumps(dict(finished=True,complete=True)))}
        drain_started_children(children,self.state,lambda:None)
        self.assertTrue(self.state['children_closed_after_error'][0]['reported_complete']);self.check_incomplete()

    def test_two_real_python_children_finish_naturally_before_return(self):
        children={};markers=[]
        for i,delay in enumerate((.15,.35)):
            marker=self.folder/('done'+str(i));markers.append(marker)
            command=[sys.executable,'-I','-S','-B','-c',
                'import time;from pathlib import Path;time.sleep('+str(delay)+');Path('+repr(str(marker))+').write_text("finished")']
            child=subprocess.Popen(command,creationflags=0x08000000)
            children[(i,'native')]=self.item(child,name='result'+str(i),raw=None)
        drain_started_children(children,self.state,lambda:None)
        self.assertTrue(all(path.read_text()=='finished'for path in markers))
        self.assertEqual(len(self.state['children_closed_after_error']),2)
        self.assertTrue(all(row['returncode']==0 for row in self.state['children_closed_after_error']))
        self.check_incomplete()


if __name__=='__main__':unittest.main()
