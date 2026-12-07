from pathlib import Path
import hashlib,io,json,os,shutil,sys,unittest
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);source=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.cold_budget import coverage,declare_candidate_limit
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
r=load(c/'request.json');snapshot=_source_snapshot(source,r['tool_root']);(c/'source-snapshot.json').write_bytes((json.dumps(snapshot,indent=2)+'\n').encode());fixture=c/'two-sweep-fixture';fixture.mkdir()
for n,p in [('count-job.json',b/'controls/windows-branch-measured-count-M4-a3/job.json'),('resistance-job.json',b/'controls/windows-offline-n4-branch-on-a2/science-job.json')]:shutil.copyfile(p,fixture/n)
os.environ['TIMELEARNER_TWO_SWEEP_SOURCE']=str(fixture)
suite=unittest.TestSuite()
for name in ['test_candidate_limit_training','test_cold_budget','test_n0_length_policy','test_count_two_sweep_declaration']:suite.addTests(unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.'+name))
expected=suite.countTestCases();stream=io.StringIO();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(c/'tests.log').write_text(stream.getvalue(),encoding='utf-8',newline='\n')
p=Path(r['source_job']);original=file_record(p);assert original['sha256']==r['source_job_sha256'];job=load(p);controls=[]
for cap in r['study_order']:
 changed=declare_candidate_limit(job,run_id=r['run_ids'][str(cap)],candidates_per_input=cap)
 before=json.loads(json.dumps(job));before['configuration']['run_id']=changed['configuration']['run_id'];before['configuration']['search']['maximum_candidates_per_input']=cap;before['sha256']=changed['sha256'];assert before==changed
 controls.append(dict(cap=cap,job_sha256=changed['sha256'],coverage=coverage(changed),source_original_unchanged=file_record(p)==original))
proof=dict(kind='timelearner_Classic_candidate_cap_worker_declaration_checks',schema_version=1,tool_root=r['tool_root'],tests=expected,run=result.testsRun,failures=[dict(test=str(t),traceback=s)for t,s in result.failures],errors=[dict(test=str(t),traceback=s)for t,s in result.errors],skipped=[dict(test=str(t),reason=s)for t,s in result.skipped],successful=result.wasSuccessful()and result.testsRun==expected and not result.skipped,real_original_source=original,real_case_controls=controls,declaration_checks_only=True,native_training_not_executed=True,scientific_verdict=None)
(c/'tests-result.json').write_bytes((json.dumps(proof,indent=2)+'\n').encode());assert proof['successful'],'candidate_limit_or_existing_budget_regressions_failed';print(json.dumps(dict(tests=expected,successful=True,real_case_cap_controls=len(controls))))
