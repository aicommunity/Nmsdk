from pathlib import Path
import ast,hashlib,json,os,subprocess,sys
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
job='Jump12-split-output-archive-contract26-20261202';D=T/(job+'-controls');D.mkdir()
source=(T/'tl-prepare-observer-sdk-pair-packets-20261202.py').read_text('utf8');tree=ast.parse(source)
for n in tree.body:
 if isinstance(n,ast.FunctionDef)and n.name in ('git','projection'):exec(compile(ast.Module(body=[n],type_ignores=[]),'<projection-builder>','exec'))
head=git(R,'rev-parse','HEAD').decode().strip()
projection_record=projection(R,head,['Scripts/'],'source')
(D/'projection.json').write_bytes((D/'source.json').read_bytes())
old=T/'Jump12-runtime-transition-policy16-20261202-controls'
worker=(old/'worker.py').read_text('utf8')
worker=worker.replace("t['testsRun']==16 and t['expected_tests']==16", "t['testsRun']==q['expected_tests'] and t['expected_tests']==q['expected_tests']")
worker=worker.replace('Linux_frozen_orders_runtime_transition_policy_checks','Linux_split_output_archive_contract_checks')
worker=worker.replace('admission_tests_not_exact_eight','admission_tests_incomplete')
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
runner='''from pathlib import Path
import sys,json,unittest
q=json.loads(Path(sys.argv[1]).read_bytes());O=Path(sys.argv[2]);sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in q['test_modules'])
r=unittest.TextTestRunner(verbosity=2).run(suite)
v=dict(testsRun=r.testsRun,expected_tests=q['expected_tests'],skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),new_Native_calls=0)
with(O/'tests.json').open('x')as f:json.dump(v,f,indent=2)
if not(r.testsRun==q['expected_tests']and not(r.skipped or r.failures or r.errors)):raise SystemExit(1)
'''
ast.parse(runner,feature_version=(3,10));(D/'test_runner.py').write_text(runner,'utf8')
modules=['Scripts.StructTrain.TimeLearner.tests.'+n for n in ('test_closed_split_output','test_closed_primary_bundle','test_closed_cadence_data2_archive')]
count=sum(sum(isinstance(n,ast.FunctionDef)and n.name.startswith('test_')for n in ast.walk(ast.parse((R/('Scripts/StructTrain/TimeLearner/tests/'+m.rsplit('.',1)[1]+'.py')).read_text('utf8'))))for m in modules)
assert count==26
q=dict(kind='timelearner_split_output_archive_contract_acceptance',schema_version=1,base='/home/user/Nmsdk-experiments',job_id=job,unit='timelearner-'+job,
 actor='/home/user/Nmsdk-experiments/operators/split-output-archive-'+head[:12]+'-20261202',actor_commit=head,
 bootstrap_actor='/home/user/Nmsdk-experiments/operators/runtime-transition-policy-adadefa6c125-20261202',
 worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),maximum_wait_seconds=3600,maximum_output_bytes=256*1024**2,
 expected_tests=count,test_modules=modules,new_Native_calls=0,full_scientific_cohort_verified=False)
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
launch=control_dispatch('12',q['base'],job,D,memory=512*1024**2,wall=4200)
doc=dict(request=q,launch=launch,projection=dict(commit=head,selected_files=projection_record['selected_files'],pack=projection_record['pack']))
(T/'tl-split-archive-contract26-dispatch-20261202.json').write_text(json.dumps(doc,indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,tests=count,launch=launch,actor_commit=head,new_Native_calls=0)))
