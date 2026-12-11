import json,sys,io,unittest,os,importlib.util
from pathlib import Path
source,output=sys.argv[1:];sys.path.insert(0,source);out=Path(output).parent
from Scripts.StructTrain.TimeLearner.recording_validation import MODULES
from Scripts.StructTrain.TimeLearner.tests import test_contained_runner as cases
baseline=Path('/home/user/timelearner-refactor/readbacks/Recording-JumpPython-20261211-a2/source/Scripts/StructTrain/TimeLearner/contained_runner.py')
sp=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.contained_runner_baseline',baseline);module=importlib.util.module_from_spec(sp);sp.loader.exec_module(module)
fixed=cases.execute;cases.execute=module.execute;log=io.StringIO();os.environ['TIMELEARNER_CONTAINED_RUNNER_EVIDENCE_DIR']=str(out/'negative-evidence')
negative=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('ContainedRunnerTest.test_ready_after_first_monitor_is_measured_before_ack',cases))
(out/'negative.log').write_text(log.getvalue(),encoding='utf-8');assert negative.testsRun==1 and len(negative.errors)==1 and not negative.failures and not negative.skipped and 'performance_metrics_incomplete:None' in negative.errors[0][1]
cases.execute=fixed;os.environ['TIMELEARNER_CONTAINED_RUNNER_EVIDENCE_DIR']=str(out/'positive-evidence')
names=['Scripts.StructTrain.TimeLearner.tests.'+n for n in MODULES]+['Scripts.StructTrain.TimeLearner.tests.test_contained_runner.ContainedRunnerTest.'+n for n in ['test_ready_after_first_monitor_is_measured_before_ack','test_cooperative_capture_reads_actual_python_process_maps_before_ack','test_wrong_capture_identity_stops_the_owned_group_without_ack']]
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
def ids(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):yield from ids(t)
  else:yield t.id()
identities=list(ids(suite));log=io.StringIO();r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
Path(output).with_suffix('.log').write_text(log.getvalue(),encoding='utf-8')
q=dict(kind='recording_capture_ready_race_validation',schema_version=1,testsRun=r.testsRun,test_ids=identities,failures=[(t.id(),v) for t,v in r.failures],errors=[(t.id(),v) for t,v in r.errors],skipped=[(t.id(),v) for t,v in r.skipped],negative_control=dict(testsRun=1,expected_errors=1,reason='performance_metrics_incomplete:None',old_runner_reproduced_race=True),source_commit='c67660530c214c26a46163673f9e72c5e09000df',native_neural_calculation=False,full_R1_R4_acceptance=False,scientific_verdict=None)
Path(output).write_text(json.dumps(q,indent=2)+'\n',encoding='utf-8');assert r.testsRun==161 and not r.failures and not r.errors and not r.skipped
