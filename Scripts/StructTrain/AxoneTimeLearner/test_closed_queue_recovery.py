"""Integrity failures plus an actual Windows handle denying atomic replacement."""
import copy
import ctypes
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import closed_queue_recovery as r

FIXTURE=None


class ClosedState(unittest.TestCase):
    def check_reject(self,change):
        plan,original,completed=FIXTURE
        prior=copy.deepcopy(original);change(prior)
        with self.assertRaises((ValueError,KeyError)):r.validate_prior(plan,prior,completed)
    def test_terminal_state(self):self.check_reject(lambda p:p.update(finished=False))
    def test_live_reader(self):self.check_reject(lambda p:p.update(reader_jobs={'9':{}}))
    def test_reading_phase(self):self.check_reject(lambda p:p['groups'][-1].update(phase='reading'))
    def test_changed_sdk(self):self.check_reject(lambda p:p.update(compiled_root_commit='0'*40))
    def test_changed_source(self):self.check_reject(lambda p:p.update(authority_implementation_commit='0'*40))
    def test_unrelated_error(self):self.check_reject(lambda p:p.update(error='another failure'))
    def test_technical_claim_reopened(self):self.check_reject(lambda p:p.update(native_retries_allowed=True))
    def test_unread_finalizer(self):
        plan,prior,completed=FIXTURE
        with self.assertRaises(ValueError):r.validate_prior(plan,prior,{})
    def test_adoption_preserves_all_rows_and_negative_error(self):
        plan,prior,completed=FIXTURE;before=copy.deepcopy(prior)
        ref=dict(path='C:/retained.json',bytes=1,sha256='a'*64)
        state=r.adopt(plan,prior,completed,producer='b'*40,prior_record=ref,admission_record=ref)
        self.assertEqual(prior,before);self.assertEqual(state['groups'],prior['groups'])
        self.assertFalse(state['finished']);self.assertFalse(state['native_retries_allowed'])
        self.assertNotIn('error',state);self.assertIn('error',prior)


class AtomicReplace(unittest.TestCase):
    def test_real_windows_open_handle(self):
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        create=kernel.CreateFileW;create.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p];create.restype=ctypes.c_void_p
        close=kernel.CloseHandle;close.argtypes=[ctypes.c_void_p];close.restype=ctypes.c_int
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';path.write_text('{"old":true}')
            handle=create(str(path),0x80000000,1,None,3,0,None)
            self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
            real=r.os.replace;failures=[]
            def observed(a,b):
                try:return real(a,b)
                except PermissionError as error:
                    failures.append(error.winerror);raise
            timer=threading.Timer(0.2,lambda:close(handle));timer.start()
            try:
                with patch.object(r.os,'replace',observed):r.atomic(path,{'new':True},timeout=3)
            finally:timer.join()
            self.assertTrue(failures);self.assertTrue(all(n in (5,32,33) for n in failures))
            self.assertEqual(json.loads(path.read_bytes()),{'new':True})
            self.assertEqual(list(Path(d).glob('*.tmp')),[])
    def test_sharing_failures_retry_only_replace(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';real=r.os.replace;calls=[]
            def replace(a,b):
                calls.append(a)
                if len(calls)<3:
                    error=PermissionError();error.winerror=(5,32)[len(calls)-1];raise error
                return real(a,b)
            with patch.object(r.os,'replace',replace):r.atomic(path,{'ok':True})
            self.assertEqual(len(set(calls)),1)
    def test_permanent_error_is_not_retried(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.object(r.os,'replace',side_effect=PermissionError('not a Windows sharing failure')) as call:
                with self.assertRaises(PermissionError):r.atomic(Path(d)/'state.json',{},timeout=0)
                self.assertEqual(call.call_count,1)
    def test_exhaustion_preserves_old_and_temporary_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';path.write_bytes(b'old')
            error=PermissionError();error.winerror=5
            with patch.object(r.os,'replace',side_effect=error):
                with self.assertRaises(PermissionError):r.atomic(path,{},timeout=0)
            self.assertEqual(path.read_bytes(),b'old');self.assertEqual(len(list(Path(d).glob('*.tmp'))),1)
    def test_new_publication_never_overwrites_existing(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';path.write_bytes(b'old')
            with self.assertRaises(FileExistsError):r.atomic(path,{},new=True)
            self.assertEqual(path.read_bytes(),b'old')
