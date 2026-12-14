import copy
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import native_sequence_control_guard as guard


class NativeControlSequenceGuard(unittest.TestCase):
    def setUp(self):
        self.config=json.loads(Path(os.environ['AXONE_SEQUENCE_CONFIG']).read_bytes())
        self.old=dict(kind='axone_reserved_native_sequence_owner',producer_root=guard.OLD_ROOT,
            finished=False,complete=False,models_executed=False,phase='waiting_for_original175_and195_closure',stages={})
        self.ready=dict(kind='axone_native_sequence_ready',producer_root='a'*40,source_admission_verified=True,
            models_executed=False,awaiting_metadata_handoff=True,pid=123,control_pipeline_root=guard.PIPELINE_ROOT,
            controller_envelope=dict(pid=123,verified=True,actual_kernel_limits=dict(flags=8712,memory_bytes=32*1024**3,maximum_processes=64)))
        self.native=dict(pid=10588,running=True,creation_unix_ms=1796592816864,owner_finished=False)
    def check(self,**kw):
        return guard.handoff(self.config,self.old,self.ready,self.native,producer_root='a'*40,
            no_native_outputs=kw.get('no_native_outputs',True),same_waiter_identity=kw.get('same_waiter_identity',True))
    def test_exact_idle288(self):self.assertTrue(self.check()['original216_not_started'])
    def test_started_stage(self):
        self.old['stages']['shared216']={}
        with self.assertRaises(ValueError):self.check()
    def test_changed_phase(self):
        self.old['phase']='first_real_shared216'
        with self.assertRaises(ValueError):self.check()
    def test_closed_owner(self):
        self.old['finished']=True
        with self.assertRaises(ValueError):self.check()
    def test_changed_old_source(self):
        self.old['producer_root']='b'*40
        with self.assertRaises(ValueError):self.check()
    def test_closed195(self):
        self.native['running']=False
        with self.assertRaises(ValueError):self.check()
    def test_reused195(self):
        self.native['creation_unix_ms']+=1
        with self.assertRaises(ValueError):self.check()
    def test_foreign_replacement(self):
        self.ready['producer_root']='b'*40
        with self.assertRaises(ValueError):self.check()
    def test_unqualified_replacement(self):
        self.ready['source_admission_verified']=False
        with self.assertRaises(ValueError):self.check()
    def test_existing_native_outputs(self):
        with self.assertRaises(ValueError):self.check(no_native_outputs=False)
    def test_wrong_waiter_identity(self):
        with self.assertRaises(ValueError):self.check(same_waiter_identity=False)
    def test_reordered_original_stages(self):
        self.config['stages'].reverse()
        with self.assertRaises(ValueError):guard.launch(self.config)
    def test_borrowed_pipeline_or_changed_caps(self):
        for key,value in (('root_commit','b'*40),('maximum_wall_seconds',48001),('direct_sequence_parent_required',False)):
            config=copy.deepcopy(self.config);config['control_pipeline'][key]=value
            with self.assertRaises(ValueError):guard.launch(config)
    def test_unbounded_replacement(self):
        self.ready['controller_envelope']['actual_kernel_limits']['memory_bytes']-=1
        with self.assertRaises(ValueError):self.check()
    def test_no_resume_on_incomplete_or_forced_closure(self):
        stages={key:dict(all_owned_processes_closed=True,sealed=True,quantity_settled=True) for key in ('shared216','targeted13')}
        job=dict(all_processes_closed=True,validity='valid',execution='completed',returncode=0,descendants_terminated=False)
        result=dict(source_root=guard.PIPELINE_ROOT,compiled_root='2d04abb47fb0feca0782f0986bd7c254aa43c8aa',finished=True,all_owned_jobs_closed=True,safe_to_resume_original_science=True)
        for key in ('all_owned_jobs_closed','safe_to_resume_original_science','finished'):
            bad=copy.deepcopy(result);bad[key]=False;self.assertFalse(guard.resume_admitted(stages,job,bad))
        bad=copy.deepcopy(job);bad['descendants_terminated']=True;self.assertFalse(guard.resume_admitted(stages,bad,result))
        stages['shared216']['sealed']=False;self.assertFalse(guard.resume_admitted(stages,job,result))
    def test_safely_closed_negative_does_not_block_science(self):
        stages={key:dict(all_owned_processes_closed=True,sealed=True,quantity_settled=True) for key in ('shared216','targeted13')}
        job=dict(all_processes_closed=True,validity='valid',execution='process_error',returncode=1,descendants_terminated=False)
        result=dict(source_root=guard.PIPELINE_ROOT,compiled_root='2d04abb47fb0feca0782f0986bd7c254aa43c8aa',finished=True,all_owned_jobs_closed=True,safe_to_resume_original_science=True,complete=False)
        self.assertTrue(guard.resume_admitted(stages,job,result))
    def test_real_windows_sharing_failure_does_not_reexecute_work(self):
        spec=importlib.util.spec_from_file_location('test_sequence300_driver',os.environ['AXONE_SEQUENCE_DRIVER']);driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);create=kernel.CreateFileW
        create.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p];create.restype=ctypes.c_void_p
        close=kernel.CloseHandle;close.argtypes=[ctypes.c_void_p];close.restype=ctypes.c_int
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'state.json';path.write_bytes(b'old');handle=create(str(path),0x80000000,1,None,3,0,None)
            self.assertNotEqual(handle,ctypes.c_void_p(-1).value);real=driver.os.replace;failures=[]
            def observed(a,b):
                try:return real(a,b)
                except PermissionError as error:failures.append(error.winerror);raise
            timer=threading.Timer(.2,lambda:close(handle));timer.start()
            try:
                with patch.object(driver.os,'replace',observed):driver.save(path,{'new':True})
            finally:timer.join()
            self.assertTrue(failures);self.assertEqual(json.loads(path.read_bytes()),{'new':True})
    def test_wrong_pipeline_in_ready(self):
        self.ready['control_pipeline_root']='b'*40
        with self.assertRaises(ValueError):self.check()
