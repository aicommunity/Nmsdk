"""Actual stopped-node metadata plus private real Windows lock fault fixtures."""
import ast,copy,importlib.util,json,subprocess,sys,time,unittest
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436')
SOURCE=C/'node-reservation278-source-qualification-01/source';sys.path[:0]=[str(SDK)]
path=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/node_native_reservation.py'
spec=importlib.util.spec_from_file_location('node278_subject',path);c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
baseline,actual_proof,inputs=c.inspect_stopped_node();now=time.time()
def shape(path):
    tree=ast.parse(path.read_bytes());return ast.dump(next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='exclusive_dispatch'),include_attributes=False)
assert shape(SDK/'Scripts/StructTrain/AxoneTimeLearner/run_main_evaluation_pipeline.py')==shape(Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b\Scripts\StructTrain\AxoneTimeLearner\run_main_evaluation_pipeline.py'))
class StoppedNodeChecks(unittest.TestCase):
    def bad(self,value,reason=None):
        with self.assertRaisesRegex(ValueError,reason or 'node_native_reservation_'):c.validate(value,now)
    def test_actual_closed_node_is_inspected_without_acquiring_its_lock(self):
        self.assertTrue(actual_proof['original_group_preserved']);self.assertFalse(actual_proof['scientific_matrix_complete']);c.validate(baseline,now)
    def test_unfinished_poller_is_rejected(self):
        x=copy.deepcopy(baseline);x['owner']['finished']=False;self.bad(x,'poller_not_terminal')
    def test_another_node_cannot_borrow_the_reservation(self):
        x=copy.deepcopy(baseline);x['owner']['execution_node']='MINIPC';self.bad(x,'original_poller_scope')
    def test_scientific_producer_is_frozen(self):
        x=copy.deepcopy(baseline);x['owner']['scientific_producer_root']='a'*40;self.bad(x,'original_poller_scope')
    def test_compiled_science_root_is_frozen(self):
        x=copy.deepcopy(baseline);x['owner']['compiled_root_commit']='a'*40;self.bad(x,'original_poller_scope')
    def test_shared_and_local_terminal_receipts_must_agree(self):
        x=copy.deepcopy(baseline);x['shared_owner']['complete']=True;self.bad(x,'shared_poller_receipt_changed')
    def test_unobserved_group_exit_is_not_closure(self):
        x=copy.deepcopy(baseline);x['owner']['groups'][0]['group_exit_observed']=False;self.bad(x)
    def test_incomplete_consolidation_cannot_free_the_host(self):
        x=copy.deepcopy(baseline);x['owner']['groups'][0]['consolidated_closed_group']=False;self.bad(x)
    def test_creation_identity_cannot_change(self):
        x=copy.deepcopy(baseline)
        for g in(x['owner']['groups'][0],x['closed_group'],x['shared_owner']['groups'][0]):g['process_times']['creation_filetime']='1'
        self.bad(x,'original_group_exit_identity')
    def test_missing_exit_time_cannot_be_inferred(self):
        x=copy.deepcopy(baseline)
        for g in(x['owner']['groups'][0],x['closed_group'],x['shared_owner']['groups'][0]):g['process_times']['exit_filetime']=g['process_times']['creation_filetime']
        self.bad(x,'original_group_exit_identity')
    def test_a_live_original_group_process_is_rejected(self):
        x=copy.deepcopy(baseline);x['process_probe']['original_running']=True;self.bad(x,'original_group_process_still_live')
    def test_all_owned_jobs_must_really_be_closed(self):
        x=copy.deepcopy(baseline);x['archive_group']['all_owned_worker_jobs_closed']=False;self.bad(x,'original_owned_jobs_not_closed')
    def test_technical_group_is_not_promoted_to_scientific_completion(self):
        x=copy.deepcopy(baseline);x['archive_group']['complete']=True;self.bad(x,'original_owned_jobs_not_closed')
    def test_both_freshness_endpoints_remain_unavailable_for_reservation(self):
        stamp=baseline['availability']['utc_unix']
        for age in(0,119,120):
            with self.subTest(age=age),self.assertRaisesRegex(ValueError,'availability_still_fresh'):c.validate(baseline,stamp+age)
        c.validate(baseline,stamp+121)
    def test_future_heartbeat_is_not_a_stale_heartbeat(self):
        with self.assertRaisesRegex(ValueError,'availability_still_fresh'):c.validate(baseline,baseline['availability']['utc_unix']-1)
    def test_nonfinite_wall_clock_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'availability_still_fresh'):c.validate(baseline,float('nan'))
    def test_queued_running_or_automatic_poller_task_is_rejected(self):
        for field,value in(('state',2),('state',4),('triggers',1),('instances',1),('result',0)):
            x=copy.deepcopy(baseline);x['task'][field]=value
            with self.subTest(field=field,value=value):self.bad(x,'poller_task_not_quiescent')
    def test_an_unclaimed_new_ticket_prevents_reservation(self):
        x=copy.deepcopy(baseline);x['ticket_names'].append('g09.json');self.bad(x,'unexpected_or_unclaimed_ticket')
    def test_a_missing_original_claim_is_rejected(self):
        x=copy.deepcopy(baseline);x['claim_names']=[];self.bad(x,'unexpected_or_unclaimed_ticket')
    def test_original_ticket_conditions_cannot_be_changed(self):
        x=copy.deepcopy(baseline);x['ticket']['condition_ids']=[];self.bad(x,'original_ticket_conditions')
    def test_a_claim_of_another_output_directory_is_rejected(self):
        x=copy.deepcopy(baseline);x['claim']['output']='C:/other';self.bad(x,'original_claim_scope')
    def test_an_immutable_claim_cannot_be_rewritten_as_complete(self):
        x=copy.deepcopy(baseline);x['claim']['finished']=True;self.bad(x,'original_claim_was_rewritten')
    def test_ticket_bytes_are_bound_to_the_actual_group(self):
        x=copy.deepcopy(baseline);x['ticket_record']['sha256']='f'*64;self.bad(x,'original_ticket_bytes_changed')
    def test_another_scheduler_action_cannot_use_the_old_certificate(self):
        x=copy.deepcopy(baseline);x['task']['actions'][0]['arguments']='other';self.bad(x,'poller_task_action_changed')
    def test_closed_native_barriers_preserve_both_actual_revisions(self):
        owners=[dict(root_commit=root,finished=True,native_owned_job=dict(all_processes_closed=True))for root in
            ('ce7def2ee29790f77d791f5d43e3da7780ab3fb6','732244a2a3cb8c120225db88d2a6e19ebfb1a3d7')]
        self.assertTrue(c.native_barriers_closed(owners));owners[0]['root_commit']='0'*40;self.assertFalse(c.native_barriers_closed(owners))
    def test_unfinished_or_unclosed_native_cannot_release_the_host(self):
        owners=[dict(root_commit=root,finished=True,native_owned_job=dict(all_processes_closed=True))for root in
            ('ce7def2ee29790f77d791f5d43e3da7780ab3fb6','732244a2a3cb8c120225db88d2a6e19ebfb1a3d7')]
        for field in('finished','native_owned_job'):
            x=copy.deepcopy(owners);x[1][field]=False if field=='finished'else dict(all_processes_closed=False)
            self.assertFalse(c.native_barriers_closed(x))
        self.assertFalse(c.native_barriers_closed(owners[:1]))
class ActualPrivateWindowsLocks(unittest.TestCase):
    def child(self,path):
        entry=SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Operations/node-reservation-278/mutex-child278.py'
        result=subprocess.run([sys.executable,'-I','-S','-B',str(entry),'--lock',str(path)],capture_output=True,timeout=30,creationflags=0x08000000)
        self.assertIn(result.returncode,(0,3),result.stderr.decode(errors='replace'));self.assertFalse(json.loads(result.stdout)['models_executed']);return result.returncode
    def test_the_original_lock_excludes_an_independent_process_and_then_releases(self):
        path=Path.cwd()/'private-node.lock'
        with c.exclusive_dispatch(path):self.assertEqual(self.child(path),3)
        self.assertEqual(self.child(path),0)
    def test_waiting_node_reservation_does_not_take_the_separate_native_lock(self):
        node=Path.cwd()/'private-node-order.lock';native=Path.cwd()/'private-native-order.lock'
        with c.exclusive_dispatch(node):self.assertEqual(self.child(native),0);self.assertEqual(self.child(node),3)
suite=unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(StoppedNodeChecks),unittest.defaultTestLoader.loadTestsFromTestCase(ActualPrivateWindowsLocks)])
result=unittest.TextTestRunner(verbosity=2).run(suite)
proof=dict(kind='axone_node278_reservation_source_checks',complete=result.wasSuccessful()and result.testsRun==28 and not result.skipped,
    tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),actual_Windows_private_lock_fixtures=2,
    models_executed=False,production_node_lock_acquired=False,original_dispatch_function_identical=True,actual_stopped_node_proof=actual_proof)
(Path.cwd()/'checks.json').write_text(json.dumps(proof,indent=2)+'\n')
raise SystemExit(0 if proof['complete']else 1)
