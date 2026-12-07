from pathlib import Path
import json,subprocess,sys,os,datetime,traceback,unittest
sys.dont_write_bytecode=True
b=Path('/media/user/Data/TimeLearnerRefactor');actor=b/'source-fourth-prefix-analysis-m40-fq9';out=b/'readbacks/fourth-prefix-analysis6-m40-fq9';commit='cbeb2119bac0ec30a13a57896d99b2de40b48e05'
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 assert not out.exists();out.mkdir();stat=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=stat[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 env=dict(os.environ,GIT_TERMINAL_PROMPT='0');log=[]
 def git(*args):
  r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],capture_output=True,text=True,timeout=180,env=env);log.append(dict(arguments=list(args),returncode=r.returncode,stdout=r.stdout[-3000:],stderr=r.stderr[-3000:]));assert r.returncode==0,log[-1];return r.stdout.strip()
 assert not actor.exists();git('clone','--filter=blob:none','--no-checkout','--single-branch','--depth','1','--branch','codex/timelearner-parameterized-native-gates-20261126','https://github.com/aicommunity/Nmsdk.git',str(actor));git('-C',str(actor),'sparse-checkout','init','--cone');git('-C',str(actor),'sparse-checkout','set','Scripts');git('-C',str(actor),'checkout','--detach',commit);assert git('-C',str(actor),'rev-parse','HEAD')==commit and not git('-C',str(actor),'status','--porcelain','--untracked-files=all','--ignore-submodules=all');write(out/'source-preparation.json',dict(commit=commit,actor=str(actor),commands=log))
 sys.path.insert(0,str(actor))
 from Scripts.StructTrain.TimeLearner.validation import package_fingerprint,fixture_fingerprint
 from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.contained_runner import execute
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
 from Scripts.StructTrain.TimeLearner.external_archive import _root,store
 from Scripts.StructTrain.TimeLearner.native_evidence import load
 a=_root('/media/user/Data/Nmsdk-StructTrainExpArchive');fixtures=a/'operations/timelearner/Branch-r3-short-reference-source-fp23/reader-restored';assert (fixtures/'model.json').is_file();source_bindings={p.relative_to(fixtures).as_posix():file_record(p)for p in fixtures.rglob('*.json')};assert len(source_bindings)==20
 modules=['Scripts.StructTrain.TimeLearner.tests.test_fourth_probe_prefix']
 def ids(s):
  for x in s:
   if isinstance(x,unittest.TestSuite):yield from ids(x)
   else:yield x.id()
 tests=sorted(ids(unittest.TestLoader().loadTestsFromNames(modules)));assert len(tests)==6
 count,fp=fixture_fingerprint(fixtures,'**/*.json');assert count==20;names=['TIMELEARNER_FOURTH_PREFIX_SOURCE'];suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id='actual_complete_fourth_probe_prefix6_fq9',package_fingerprint=package_fingerprint(),modules=modules,expected_test_ids=tests,fixtures={n:dict(pattern='**/*.json',files=count,fingerprint=fp)for n in names});write(out/'suite.json',suite);runtime=dict(schema_version=2,source_closure=dict(kind='fourth_history_declared_preparation_gate',root_commit=commit),executable=file_record(Path(sys.executable)),app_ini=file_record(out/'suite.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='metadata_and_protocol_preparation_not_native_experiment'));runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime);args=['-B','-m','Scripts.StructTrain.TimeLearner.validation',str(out/'suite.json'),'--output',str(out/'validation')]
 for n in names:args+=['--fixture',n+'='+str(fixtures)]
 process=execute(runtime,args,actor,out/'process',7200,memory_bytes=4*1024**3,tasks=64,cooperative_capture=False);write(out/'process-result.json',process);result=load(out/'validation/result.json');assert process['execution']=='completed'and process['returncode']==0 and process['all_processes_closed'];assert result['assertion_status']=='passed'and result['executed_tests']==6 and not result['skipped'];assert not git('-C',str(actor),'status','--porcelain','--untracked-files=all','--ignore-submodules=all');write(out/'terminal.json',dict(execution='completed',validity='valid',root_commit=commit,actual_tests=6,actual_complete_historical_observation_tests=6,all_processes_closed=True,new_native_experiment=False,scientific_verdict=None));files={'source-recipes/gate.py':Path(__file__)}
 for p in out.rglob('*'):
  if p.is_file():files[p.relative_to(out).as_posix()]=p
 for m in ['frozen_fourth_pulse_analysis.py','frozen_fourth_pulse_history.py','tests/test_fourth_probe_prefix.py']:files['actual-source/'+m]=actor/'Scripts/StructTrain/TimeLearner'/m
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);refs={n:store(out/'packed'/n,a)for n in ['bundle.json','primary.tar.xz']};record=dict(kind='timelearner_fourth_probe_prefix_gate',schema_version=1,root_commit=commit,objects=refs,members=len(packed['members']),source_bindings=source_bindings,actual_tests=6,actual_complete_historical_observation_tests=6,process=process,result=result,all_processes_closed=True,new_native_experiment=False,independent_restoration_pending=True,scientific_verdict=None);catalog=a/'experiments/2026-11-26/Branch-fourth-prefix-analysis6-fq9.json';assert not catalog.exists();write(catalog,record);write(out/'archive-result.json',dict(catalog=file_record(catalog),record=record));print(json.dumps(dict(catalog=file_record(catalog),members=len(packed['members']),actual_tests=6,all_closed=True)))
except BaseException as e:
 error=dict(operation_error=str(e),traceback=traceback.format_exc());print(json.dumps(error))
 if out.exists()and not(out/'failure.json').exists():write(out/'failure.json',error)
 raise
