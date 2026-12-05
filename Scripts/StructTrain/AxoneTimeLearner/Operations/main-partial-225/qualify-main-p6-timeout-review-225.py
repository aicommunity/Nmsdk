"""Review real closed timeout evidence; issue no scientific execution ticket."""
import copy,hashlib,importlib.util,json,socket,sys,traceback,unittest
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('timeout_review',Path(__file__).with_name('main_p6_timeout_review.py'))
rules=importlib.util.module_from_spec(s);s.loader.exec_module(rules)
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
out=CTL/'main-p6-timeout-technical-review-225-01';assert not out.exists();out.mkdir()
state=dict(kind='axone_main_p6_timeout_review_source_qualification',finished=False,complete=False,models_executed=False)
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    group_path=DATA/'Experiments/main-eval-native-0af2f8e0-g00-01/result.json';group=read(group_path)
    legacy_path=CTL/'main-p6-remaining-211-01/result.json';legacy=read(legacy_path)
    models_path=CTL/'retained-postcal-models-225-01/result.json';models=read(models_path)
    paths=[DATA/'Experiments'/f'retained-main-p6-225-{i:03d}-01'/'result.json'for i in range(10)]
    partial=[read(p)for p in paths];ids=[r['case_id']for r in partial]
    inventory=read(CTL/'main-p6-first-group-inventory-223-02/result.json');assert ids==[r['case_id']for r in inventory['cases']]
    arguments=[ids,group,legacy,partial,models]
    for r in partial:
        pointer=DATA/'Seals'/r['attempt_id']/'pointer.archive.json'
        assert record(pointer)['sha256']==r['native_pointer_sha256']
    review=rules.review(*arguments)
    closed=dict(permanent_claim_exists=False,native_output_exists=False,execution_receipt_exists=False)
    config=dict(id='unstarted_scope_fixture',execution_limits=dict(maximum_wall_seconds=19580,maximum_memory_bytes=1024**3,maximum_primary_bytes=2*1024**3))
    class ActualEvidenceReview(unittest.TestCase):
        def test_actual_evidence_retains_negative_scientific_status(self):
            v=rules.review(*arguments);self.assertFalse(v['first_group_success_review_issued']);self.assertFalse(v['remaining_groups_execution_authorized'])
        def reject(self,index,mutate):
            changed=copy.deepcopy(arguments);mutate(changed[index])
            with self.assertRaises(ValueError):rules.review(*changed)
        def test_open_job(self):self.reject(1,lambda v:v.update(all_owned_worker_jobs_closed=False))
        def test_started_legacy_batch(self):self.reject(2,lambda v:v.update(batches=[dict(started=True)]))
        def test_partial_reader_missing(self):self.reject(3,lambda v:v[0].update(analysis_complete=False))
        def test_promoted_failed_native(self):self.reject(3,lambda v:v[0].update(native_execution_verified=True))
        def test_changed_missing_tail(self):self.reject(3,lambda v:v[0]['missing_windows'].pop())
        def test_graph_not_checked(self):self.reject(4,lambda v:v.update(complete=False))
        def test_wall_is_only_a_proposal_and_keeps_other_limits(self):
            proposed=rules.propose_wall_profile(config,review,closed);limits=copy.deepcopy(proposed['proposed_limits']);self.assertEqual(limits.pop('maximum_wall_seconds'),86400)
            old=copy.deepcopy(config['execution_limits']);old.pop('maximum_wall_seconds');self.assertEqual(limits,old);self.assertFalse(proposed['execution_authorized'])
        def test_no_first_group_retry(self):
            v=copy.deepcopy(config);v['id']=ids[0]
            with self.assertRaises(ValueError):rules.propose_wall_profile(v,review,closed)
        def test_no_already_claimed_condition(self):
            with self.assertRaises(ValueError):rules.propose_wall_profile(config,review,dict(closed,permanent_claim_exists=True))
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ActualEvidenceReview)
    with(out/'tests.log').open('x')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    assert result.wasSuccessful() and result.testsRun==10 and not result.skipped
    review['input_evidence']=[record(p)for p in [group_path,legacy_path,models_path,*paths]]
    (out/'technical-review.json').write_text(json.dumps(review,indent=2)+'\n')
    proposal=rules.propose_wall_profile(config,review,closed)
    state.update(complete=True,tests_passed=10,review=record(out/'technical-review.json'),
        proposal_scope_only=proposal['execution_authorized']is False,new_model_execution_authorized=False)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
