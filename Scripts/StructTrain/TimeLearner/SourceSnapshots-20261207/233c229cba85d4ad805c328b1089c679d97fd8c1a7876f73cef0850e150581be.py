from pathlib import Path
import importlib.util,json,sys,traceback,unittest
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 request=load(c/'request.json')
 for leaf,origin in request['sources'].items():assert file_record(c/leaf)['sha256']==origin['sha256']
 names=[('physical_threshold_proposal.py','Scripts.StructTrain.TimeLearner.physical_threshold_proposal'),('test_physical_threshold_proposal.py','Scripts.StructTrain.TimeLearner.tests.test_physical_threshold_proposal')]
 for leaf,name in names:
  spec=importlib.util.spec_from_file_location(name,c/leaf);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(sys.modules[names[-1][1]].PhysicalThresholdProposalTest)
 with(c/'tests.log').open('x',encoding='utf-8')as log:r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
 checks=dict(testsRun=r.testsRun,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),successful=r.wasSuccessful());write(c/'unit-checks.json',checks);assert r.testsRun==9 and r.wasSuccessful()and not r.skipped
 out=b/'jobs/classic-policy4-data2-baseline8-dj10';terminal=load(out/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['complete_observations']==8
 assert all(not live(api,k,load(p))for p in out.rglob('owned-process.json'))
 native=out/'native';model=load(native/'model.json');job=load(native/'job.json');assert model['model_revision']==request['source_model_revision']
 module=sys.modules[names[0][1]];assert module.RULE==request['rule'];proposal=module.propose_physical_same_matrix_threshold(native,job,model);write(c/'proposal.json',proposal)
 write(c/'terminal.json',dict(kind='timelearner_Classic_policy4_actual_baseline_threshold_proposal',schema_version=1,tests=checks,proposal_status=proposal['status'],threshold=proposal['threshold'],nonspiking_proxy=proposal['nonspiking_proxy'],baseline_terminal=file_record(out/'terminal.json'),proposal=file_record(c/'proposal.json'),source_training_outcome='budget_exhausted',complete_observations=8,actual_native_threshold_confirmation_required=True,scientific_verdict=None))
except BaseException as e:
 write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
