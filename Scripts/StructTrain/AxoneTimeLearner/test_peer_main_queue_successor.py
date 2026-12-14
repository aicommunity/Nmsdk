"""Policy fixtures and owned Windows metadata processes, never neural models."""
import copy,os,sys,time,unittest
from pathlib import Path
import peer_main_pipeline_queue as q
import peer_main_queue_successor as s
import test_peer_main_pipeline_queue as base
import test_peer_main_technical_closure as technical
PLAN=base.PLAN

def reference(path):return dict(base.reference(),path=path)

def fixture():
    assignments={1:'RYZEN7-5825U',2:'MINIPC',3:'AQUA3060',4:'RYZEN7-5825U',5:'MINIPC',6:'AQUA3060',7:'RYZEN7-5825U',8:'MINIPC'}
    rows=[];completed={}
    for group,node in assignments.items():
        row=dict(group_ordinal=group,execution_node=node,condition_ids=copy.deepcopy(PLAN['groups'][group-1]['condition_ids']),
            phase='complete'if group<=5 else'review'if group==6 else'published')
        if group<=5:
            final=copy.deepcopy(base.numeric());final.update(group_ordinal=group,execution_node=node)
            for case,name in zip(final['cases'],row['condition_ids']):case['case_id']=name
            completed[group]=final;row.update(finalizer=reference('C:/fixture-only/g'+str(group)+'/result.json'),finalizer_owned_job=base.job())
        if group==6:row['error']='original technical refusal retained'
        rows.append(row)
    prior=dict(kind='axone_peer_main_dynamic_queue',queue_source_commit=s.QUEUE,scientific_producer_root=q.SCIENCE_PRODUCER,
        compiled_root_commit=q.p.ROOT,authority_implementation_commit=s.PREVIOUS,finished=False,complete=False,
        models_executed_by_authority=False,training_repeated=False,original_g00_repeated=False,maximum_nodes=3,maximum_readers=2,
        groups=rows,reader_jobs={'5':dict(finalizer_output='C:/fixture-only/g5')},last_bin_commit='d'*40,
        failures=[dict(group=6,error='original failure retained')],predecessor=base.reference())
    prior_ref=reference('C:/fixture-only/old/result.json')
    creation=str((1796528843414+11644473600000)*10000)
    fence=dict(kind=s.KIND,finished=True,complete=True,models_stopped=False,Native_repeated=False,old_result_modified=False,
        dispatch_tickets_modified=False,claims_modified=False,old_authority_stopped=True,same_process_handle_used=True,
        no_worker_children_verified=True,console_closed_naturally=True,original_files_preserved=True,last_bin_ref_preserved=True,
        target=dict(pid=5304,expected_creation_unix_ms=1796528843414,identity=dict(creation_filetime=creation),
            same_handle_exit_times=dict(creation_filetime=creation,exit_filetime=str(int(creation)+10000000))),
        console_pid=6772,console_identity=dict(creation_filetime=str((1796528843468+11644473600000)*10000)),
        predecessor=prior_ref,tickets_inventory=base.reference(),claims_inventory=base.reference(),process_image=base.reference())
    return dict(plan=PLAN,prior=prior,completed=completed,closure=technical.closure(6,'AQUA3060'),closure_job=base.job(),
        producer='e'*40,prior_record=prior_ref,fence=fence,fence_record=base.reference(),closure_record=base.reference())

class Successor(unittest.TestCase):
    def test_01_preserves_every_original_assignment_and_packet(self):
        v=fixture();result=s.adopt(**v)
        self.assertEqual([(r['group_ordinal'],r['execution_node'],r['condition_ids'])for r in result['groups']],
            [(r['group_ordinal'],r['execution_node'],r['condition_ids'])for r in v['prior']['groups']])
    def test_02_closed_cached_reader_is_not_a_live_reader(self):
        v=fixture();result=s.adopt(**v);self.assertEqual(result['reader_jobs'],{});self.assertEqual(v['prior']['reader_jobs'].keys(),{'5'})
    def test_03_live_reader_blocks_handoff(self):
        v=fixture();v['prior']['groups'][4]['phase']='reading'
        with self.assertRaises(ValueError):s.adopt(**v)
    def test_04_unknown_cached_reader_blocks_handoff(self):
        v=fixture();v['prior']['reader_jobs']['7']=dict(finalizer_output='C:/not-closed')
        with self.assertRaises(ValueError):s.adopt(**v)
    def test_05_completed_reader_requires_all_actual_outcomes(self):
        v=fixture();v['completed'][5]['cases'][0]['reader_complete']=False
        with self.assertRaises(ValueError):s.adopt(**v)
    def test_06_fence_cannot_target_a_reused_pid(self):
        for field,value in (('pid',5305),('expected_creation_unix_ms',1796528843415)):
            v=fixture();v['fence']['target'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):s.adopt(**v)
    def test_07_same_handle_exit_is_required(self):
        v=fixture();v['fence']['target']['same_handle_exit_times']['creation_filetime']='1'
        with self.assertRaises(ValueError):s.adopt(**v)
    def test_08_worker_children_or_changed_claims_block_adoption(self):
        for field,value in (('no_worker_children_verified',False),('claims_modified',True),('dispatch_tickets_modified',True),('models_stopped',True)):
            v=fixture();v['fence'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):s.adopt(**v)
    def test_09_fenced_predecessor_bytes_are_bound(self):
        v=fixture();v['prior_record']=dict(v['prior_record'],sha256='f'*64)
        with self.assertRaises(ValueError):s.adopt(**v)
    def test_10_technical_closure_cannot_promote_scientific_success(self):
        v=fixture();v['closure']['classification_attested']=True
        with self.assertRaises(ValueError):s.adopt(**v)
    def test_11_previous_failures_and_original_document_are_preserved(self):
        v=fixture();before=copy.deepcopy(v['prior']);result=s.adopt(**v)
        self.assertEqual(v['prior'],before);self.assertEqual(result['failures'],before['failures'])
        self.assertEqual(result['groups'][5]['error'],before['groups'][5]['error'])
    def test_12_only_unassigned_conditions_become_eligible(self):
        v=fixture();result=s.adopt(**v)
        candidate=q.next_assignment(PLAN,result['groups'],'AQUA3060',True)
        self.assertEqual(candidate['group_ordinal'],9);self.assertEqual(candidate['condition_ids'],PLAN['groups'][8]['condition_ids'])
        self.assertIsNone(q.next_assignment(PLAN,result['groups'],'AQUA3060',False))
        closed=dict(finished=True,native_owned_job=dict(all_processes_closed=True))
        self.assertTrue(s.native_barriers_closed('AQUA3060',[closed,closed]))
        for owners in ([],[closed], [closed,dict(finished=False)], [closed,dict(finished=True)]):
            self.assertFalse(s.native_barriers_closed('AQUA3060',owners))
        self.assertTrue(s.native_barriers_closed('MINIPC',[]))
    def test_13_source_and_native_runtime_revisions_cannot_change(self):
        for field in ('queue_source_commit','scientific_producer_root','compiled_root_commit','authority_implementation_commit'):
            v=fixture();v['prior'][field]='0'*40
            with self.subTest(field=field),self.assertRaises(ValueError):s.adopt(**v)
    def test_14_handoff_is_neither_full_matrix_nor_P7_admission(self):
        result=s.adopt(**fixture());self.assertFalse(result['complete']);self.assertFalse(result['execution_complete'])
        self.assertFalse(result['scientific_matrix_complete']);self.assertTrue(result['full_numeric_reading_still_required_for_every_group'])

@unittest.skipUnless(os.name=='nt','Windows metadata fixture only')
class WindowsFence(unittest.TestCase):
    def owned(self,label,child):
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        root=Path.cwd()/label;root.mkdir();entry=root/'fixture.py';ready=root/'ready';beat=root/'beat'
        entry.write_text("import pathlib,subprocess,sys,time\n"+
            ("subprocess.Popen([sys.executable,'-I','-S','-B','-c','import time;time.sleep(120)'],creationflags=0x08000000)\n"if child else'')+
            "pathlib.Path(sys.argv[1]).write_text('ready')\nfor_index=0\nwhile True:\n for_index+=1\n pathlib.Path(sys.argv[2]).write_text(str(for_index))\n time.sleep(.1)\n")
        worker=OwnedWorker(python=sys.executable,entry=entry,arguments=[str(ready),str(beat)],output=root/'job',
            memory_bytes=128*1024**2,maximum_processes=8,maximum_wall_seconds=60)
        deadline=time.monotonic()+10
        while not ready.exists()or not beat.exists():
            if time.monotonic()>deadline:worker.__exit__();raise RuntimeError('metadata_fixture_not_ready')
            time.sleep(.05)
        return worker,beat
    def test_15_actual_idle_metadata_process_stops_on_same_handle(self):
        import windows_metadata_fence as w
        worker,_=self.owned('idle-fence-fixture',False)
        try:
            proof=w.fence(int(worker.process.pid),worker.identity['creation_filetime'],sys.executable,lambda:dict(metadata_fixture=True))
            self.assertTrue(proof['same_process_handle_used']);self.assertTrue(proof['no_worker_children_verified'])
            job=worker.wait();self.assertTrue(job['all_processes_closed']);self.assertEqual(job['returncode'],9002)
        finally:worker.__exit__()
    def test_16_actual_child_refusal_resumes_parent_and_kills_no_worker(self):
        import windows_metadata_fence as w
        worker,beat=self.owned('child-fence-fixture',True)
        try:
            with self.assertRaisesRegex(ValueError,'metadata_has_worker_child'):
                w.fence(int(worker.process.pid),worker.identity['creation_filetime'],sys.executable,lambda:self.fail('callback must not run'))
            before=beat.read_bytes();deadline=time.monotonic()+5
            while beat.read_bytes()==before and time.monotonic()<deadline:time.sleep(.05)
            self.assertNotEqual(beat.read_bytes(),before);self.assertIsNone(worker.poll())
            cleanup=worker.cancel();self.assertTrue(cleanup['all_processes_closed'])
        finally:worker.__exit__()

if __name__=='__main__':unittest.main()
