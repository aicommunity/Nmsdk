"""Source/fault tests only; synthetic metadata never serves as Native evidence."""
import copy,ctypes,json,os,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from queue_authority_recovery import OptionalDocumentReader,predecessor_valid,QUEUE_SOURCE,SCIENCE_SOURCE,COMPILED_ROOT,PLAN_BIN,INITIAL

class QueueRecoveryTests(unittest.TestCase):
    def fixture(self):
        plan=dict(groups=[dict(condition_ids=['source_fixture_'+str(i)])for i in range(25)])
        value=dict(kind='axone_peer_main_dynamic_queue',finished=True,complete=False,queue_source_commit=QUEUE_SOURCE,
            scientific_producer_root=SCIENCE_SOURCE,compiled_root_commit=COMPILED_ROOT,last_bin_commit=PLAN_BIN,
            training_repeated=False,original_g00_repeated=False,models_executed_by_authority=False,original_runtime_uncertainty_preserved=True,
            failures=[],reader_jobs={},maximum_nodes=3,maximum_readers=2,error='PermissionError: availability.json',
            groups=[dict(group_ordinal=i,execution_node=n,condition_ids=plan['groups'][i-1]['condition_ids'],phase='bootstrap')for i,n in INITIAL.items()])
        return value,plan
    def test_denial_is_unknown_then_real_success_is_read_fresh(self):
        calls=[]
        def load(path):
            calls.append(path)
            if len(calls)==1:raise PermissionError(13,'source sharing fixture')
            return dict(ready=True,sequence=2)
        reader=OptionalDocumentReader(load);self.assertIsNone(reader.read('source_availability'));self.assertEqual(reader.read('source_availability'),dict(ready=True,sequence=2))
        self.assertEqual(len(calls),2);self.assertEqual(reader.snapshot()[0]['count'],1)
    def test_missing_and_partial_documents_are_unknown(self):
        for error in(FileNotFoundError(),json.JSONDecodeError('partial','',0)):
            def load(path):raise error
            reader=OptionalDocumentReader(load);self.assertIsNone(reader.read('source'));self.assertEqual(reader.snapshot(),[])
    def test_nonpermission_IO_error_is_not_swallowed(self):
        def load(path):raise OSError(5,'source I/O fault')
        with self.assertRaises(OSError):OptionalDocumentReader(load).read('source')
    def test_denial_records_are_bounded_and_do_not_escape_by_reference(self):
        events=[]
        def load(path):raise PermissionError(13,'source sharing fixture')
        reader=OptionalDocumentReader(load,events.append,maximum_paths=1)
        reader.read('one');reader.read('one');self.assertEqual(events[-1][0]['count'],2)
        events[-1][0]['count']=0;self.assertEqual(reader.snapshot()[0]['count'],2)
        with self.assertRaises(RuntimeError):reader.read('two')
    def test_actual_windows_exclusive_file_handle_refuses_then_recovers(self):
        self.assertEqual(os.name,'nt','server Windows fixture required; do not skip')
        from ctypes import wintypes as W
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        create=kernel.CreateFileW;create.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,ctypes.c_void_p,W.DWORD,W.DWORD,W.HANDLE];create.restype=W.HANDLE
        close=kernel.CloseHandle;close.argtypes=[W.HANDLE];close.restype=W.BOOL
        with tempfile.TemporaryDirectory(prefix='queue246-',dir=Path.cwd())as folder:
            path=Path(folder)/'availability-source-only.json';path.write_text('{"ready":true}')
            handle=create(str(path),0x80000000,0,None,3,128,None);self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
            reader=OptionalDocumentReader(lambda p:json.loads(Path(p).read_bytes()))
            try:self.assertIsNone(reader.read(path));self.assertEqual(reader.snapshot()[0]['count'],1)
            finally:self.assertTrue(close(handle))
            self.assertEqual(reader.read(path),dict(ready=True))
    def test_exact_bootstrap_failure_can_have_a_successor(self):
        value,plan=self.fixture();self.assertTrue(predecessor_valid(value,plan))
    def test_live_or_completed_authority_cannot_be_taken_over(self):
        value,plan=self.fixture()
        for field,new in(('finished',False),('complete',True),('error','other failure')):
            changed=copy.deepcopy(value);changed[field]=new
            with self.assertRaises(ValueError):predecessor_valid(changed,plan)
    def test_published_group_or_reader_blocks_simple_bootstrap_recovery(self):
        value,plan=self.fixture()
        for phase in('prepared','published','reading'):
            changed=copy.deepcopy(value);changed['groups'][0]['phase']=phase
            with self.assertRaises(ValueError):predecessor_valid(changed,plan)
        changed=copy.deepcopy(value);changed['reader_jobs']={'4':'source_reader'}
        with self.assertRaises(ValueError):predecessor_valid(changed,plan)
        changed=copy.deepcopy(value);changed['groups'].append(dict(group_ordinal=4))
        with self.assertRaises(ValueError):predecessor_valid(changed,plan)
    def test_changed_case_node_or_source_is_rejected(self):
        value,plan=self.fixture()
        for key,new in(('queue_source_commit','0'*40),('last_bin_commit','0'*40),('maximum_readers',3)):
            changed=copy.deepcopy(value);changed[key]=new
            with self.assertRaises(ValueError):predecessor_valid(changed,plan)
        changed=copy.deepcopy(value);changed['groups'][0]['condition_ids']=['different']
        with self.assertRaises(ValueError):predecessor_valid(changed,plan)
        changed=copy.deepcopy(value);changed['groups'][0]['execution_node']='MINIPC'
        with self.assertRaises(ValueError):predecessor_valid(changed,plan)

if __name__=='__main__':unittest.main(verbosity=2)
