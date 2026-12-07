from pathlib import Path
import ctypes,gzip,hashlib,importlib.util,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True
seed=Path(__file__).resolve().parent
q=json.loads((seed/'request.json').read_bytes())
out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(p,*a):
 r=subprocess.run(['git','-C',str(p),'-c','gc.auto=0',*a],capture_output=True,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW)
 with(out/'git-commands.jsonl').open('a',encoding='utf8')as f:f.write(json.dumps(dict(arguments=a,returncode=r.returncode,stderr=r.stderr.decode(errors='replace')))+'\n')
 assert r.returncode==0,r.stderr.decode(errors='replace');return r.stdout.decode().strip()
try:
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4
 t=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(x)for x in t]);write(out/'owner.json',dict(pid=os.getpid(),creation_filetime=str(t[0].value),executable=sys.executable))
 base=Path(q['worker_root']);sdk=Path(q['sdk']);runtime_dir=Path(q['runtime']);gate=Path(q['closed_gate']);nas=Path(q['archive_root'])
 assert base.is_dir()and sdk.is_relative_to(base)and runtime_dir.is_relative_to(base)and out.parent==base/'jobs'and shutil.disk_usage(base).free>4*1024**3
 sys.path.insert(0,str(sdk))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.external_archive import resolve
 from Scripts.StructTrain.TimeLearner.prepared_physical_evaluation import prepare,run
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 from Scripts.StructTrain.TimeLearner.native_gate import _environment
 refpath=resolve(q['reference_catalog'],nas);reference=load(refpath)
 readerpath=resolve(q['independent_native27_reader'],nas);reader=load(readerpath)
 assert reader['report']['all_cases_passed_without_skips']and reader['report']['actual_native_cases_verified']==27 and len(reader['report']['three_saved_DATA_cycles'])==3
 assert len(reference['observations'])==8 and reference['model_revision']==q['model_revision']and reference['threshold']==q['threshold']
 audit=load(gate/'audit/audit.json');assert load(gate/'audit/terminal.json')['audit_passed']and load(gate/'terminal.json')['native_cases']==27
 before=source_closure(sdk);assert before==audit['source_closure'];write(out/'source-before.json',before)
 spec=importlib.util.spec_from_file_location('sdk_build_inventory',sdk/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026/sdk-build.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 with gzip.open(gate/'audit/runtime-files.json.gz','rb')as f:inventory=json.load(f)
 assert helper.inventory(runtime_dir)==inventory
 c=out/'frozen-controls';c.mkdir()
 for n in ['.gitattributes','worker.py','request.json','dispatch-command.txt']:(c/n).write_bytes((seed/n).read_bytes())
 for a in [('init','-b','codex/frozen-physical8-'+q['attempt']),('config','user.name','TimeLearner worker'),('config','user.email','timelearner@localhost'),('config','gc.auto','0'),('config','maintenance.auto','false'),('add','.'),('commit','-qm','Freeze actual eight-pattern scientific DATA evaluation and independent Windows admission')]:git(c,*a)
 runtime=load(gate/'validation/runtime.json');exe=file_record(runtime_dir/'NeuroModelerConsole.exe');assert exe==audit['targets']['NeuroModelerConsole.exe']
 runtime['executable']=exe;runtime['loaded_process_files']=None;runtime['build_flags']=dict(runtime['build_flags'],role='actual frozen scientific DATA eight-pattern evaluation; existing closed SDK')
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
 modelpath=out/'source-model.json';shutil.copyfile(resolve(reference['model_data'],nas),modelpath);assert file_record(modelpath)['sha256']==reference['model_data']['sha256']
 model=load(modelpath);observations={}
 for name,ref in reference['observations'].items():
  p=resolve(ref,nas);v=load(p);assert v['sample_id']not in observations;observations[v['sample_id']]=v
 job=dict(reference['job_template']);job['run_id']=q['job_id']
 job['trials']=[dict(t,run_id=q['job_id'],trial_id=q['job_id']+'-trial-'+str(i))for i,t in enumerate(job['trials'])]
 plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=3,worker_root=str(base),job_id=q['job_id'],source_data=file_record(modelpath),runtime_manifest=file_record(c/'runtime.json'),sdk_source=str(sdk),worker_origin=q['worker_origin'],job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=14400))
 write(c/'plan.json',plan);git(c,'add','.');git(c,'commit','-qm','Freeze unchanged model threshold eight patterns and runtime before native preparation')
 with _environment({key:runtime['loader_environment'].get(key)for key in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
  prepared=prepare(c/'plan.json')
  (prepared/'.gitattributes').write_bytes(b'* -text\n')
  for a in [('init','-b','codex/physical8-'+q['attempt']),('config','user.name','TimeLearner worker'),('config','user.email','timelearner@localhost'),('config','gc.auto','0'),('config','maintenance.auto','false'),('add','.'),('commit','-qm','Freeze production physical DATA evaluation controls before Calculate')]:git(prepared,*a)
  write(out/'prepared-controls.json',dict(controls=str(prepared),commit=git(prepared,'rev-parse','HEAD'),controller_commit=git(c,'rev-parse','HEAD'),runtime_fingerprint=runtime['runtime_fingerprint'],new_Train=False))
  run(prepared)
 result_dir=Path(load(prepared/'specification.json')['output']);terminal=load(result_dir/'terminal.json');assert terminal['complete_observations']==8 and terminal['native_execution_verified']and terminal['frozen_model_verified']
 rows=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):
   observation=load(result_dir/'native'/f'trial-{i}.json');rows.append(compare(observations[observation['sample_id']],observation))
 preserved=all(r['response_preserved']for r in rows)
 write(out/'comparison.json',dict(kind='timelearner_actual_crossplatform_physical_DATA_response_comparison',schema_version=1,rows=rows,all_eight_waveforms_and_events_preserved=preserved,model_revision=q['model_revision'],threshold=q['threshold'],absolute_tolerance=1e-12,counts=terminal['counts'],independent_new_patterns=False,new_Train=False,scientific_verdict=None))
 assert source_closure(sdk)==before and helper.inventory(runtime_dir)==inventory and file_record(modelpath)==plan['source_data']
 write(out/'source-after.json',before)
 write(out/'terminal.json',dict(execution='completed',validity='valid',native_evaluation=file_record(result_dir/'terminal.json'),comparison=file_record(out/'comparison.json'),all_eight_waveforms_and_events_preserved=preserved,counts=terminal['counts'],new_Train=False,scientific_verdict=None))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
