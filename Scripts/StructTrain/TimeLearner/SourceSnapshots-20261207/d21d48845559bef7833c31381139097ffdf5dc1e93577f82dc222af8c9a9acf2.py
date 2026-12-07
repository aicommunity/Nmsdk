from pathlib import Path
import os,sys,json,copy,subprocess,hashlib
sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-terminal-physical-data8-win-a4';sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation,score_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.collector_provenance import frozen_digest

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*a],stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()
prior=b/'jobs/windows-terminal-physical-data8-native86-a4';assert load(prior/'terminal.json')['native_checks_passed'];assert load(prior/'native-gate/process/result.json')['all_processes_closed'];root=load(prior/'runtime.json');assert source_closure(source)==root['source_closure'];proof=load(b/'jobs/windows-terminal-physical-data8-completed-build-view-a4/audit.json');runtime=Path(root['executable']['path']).parent;console=runtime/'NeuroModelerConsole.exe';assert file_record(console)==proof['targets']['NeuroModelerConsole.exe']
python_gate=b/'jobs/windows-terminal-physical-data8-python3-a4'
assert load(python_gate/'terminal.json')['python_checks_passed'] is True
assert load(python_gate/'process-result.json')['all_processes_closed'] is True
assert root['source_closure']['root']['head']=='de5287ca0ae54dc1de9334992bec27c527543d6e'
assert root['source_closure']['Rdk']['head']=='561986e9f336ee5914e2d119de90b005e06f3639'
assert proof['original_build_accepted'] is True and proof['original_execution']=='completed'
assert proof['independent_rejected_build_auditor_executed'] is False
assert root['app_ini']==file_record(runtime/'NeuroModelerConsole.ini')
fixture=prior/'native-gate/native'
required=[fixture/('physical-data-frozen-'+top+suffix+'.json') for top in ('Classic','Branch') for suffix in ('-model-data','-target','-foil')]
assert all(p.is_file() for p in required)
for k,v in root['loader_environment'].items():
 if v is None:os.environ.pop(k,None)
 else:os.environ[k]=v
name='windows-terminal-data8-console2-a4';out=b/'jobs'/name;controls=b/'controls/terminal-physical-data8-console2-win-a4';assert not out.exists() and not controls.exists();out.mkdir();controls.mkdir();(controls/'producer.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n')
manifest=copy.deepcopy(root);manifest['executable']=file_record(console);manifest['loaded_process_files']=None;manifest['build_flags']['role']='actual_new_process_Console_physical_DATA_evaluation';manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write(controls/'runtime.json',manifest)
fixture=prior/'native-gate/native';jobs={};inputs={};expected={}
for top in ('Classic','Branch'):
 stem='physical-data-frozen-'+top;model=load(fixture/(stem+'-model-data.json'));run=name+'/'+top.lower();trials=[];expected[top]=[]
 for i,label in enumerate(('target','foil')):
  original=load(fixture/(stem+'-'+label+'.json'))['physical_data'];duration=.4;freq=model['configuration']['model']['frequency_hz'];expected[top].append(dict(label=label,spike_count=original['spike_count']))
  trials.append(dict(run_id=run,trial_id=run+'/'+label,sample_id=original['sample_id'],label=label,pattern_hash=original['pattern_hash'],pattern_isi=original['pattern_isi'],duration=duration,maximum_samples=int(round(freq*duration))+1,record_threshold_potential=True,reset_policy='reset_per_trial'))
 for suffix in ('-model-data','-target','-foil'):
  f=fixture/(stem+suffix+'.json');inputs[str(f)]=frozen_digest(f,64*1024**2)
 job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,owner_class='NNeuronTimeLearnerBranch' if top=='Branch' else 'NNeuronTimeLearner',implementation_id=model['implementation_id'],source_model_data=model,maximum_model_ticks=int(round(freq*.8))+10,run_id=run,coverage_policy='per_trial_windows',criterion=dict(id='post_anchor_target_whole_window_foil_v1',anchor='onset',begin_offset=0.,end_offset=None,reject_target_outside_window=True),trials=trials);job['sha256']=digest(job);jobs[top]=job;write(controls/(top+'-job.json'),job)
write(controls/'inputs.json',inputs);write(controls/'fixture-response-counts.json',expected);(controls/'SCOPE.txt').write_text('Two actual new Console processes on native frozen recognition DATA fixture graphs. Target+foil each,0.4s/reset-per-trial, full windows/frozen hash/actual input times; existing production job parser/native scheduler and common audit/scorer. SourceRootde528/Pulse0cf/Rdk561 matches accepted A4 SDK and fully accepted native86; independent Python3 prerequisite is checked. The original positive SDK is not relabelled as a rejected-build audit. No completed Train/certificate/calibration or N4 scientific working result inferred from these N2 interface fixtures. Original A1/A3 DATA8 negative outcomes retained. These two new Console processes still use N2 interface fixtures, not actual scientific N4 models.\n')
git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local');git(controls,'config','core.autocrlf','false');git(controls,'add','-f','.');git(controls,'commit','-qm','Declare actual new Console physical DATA evaluation processes on native fixtures')
write(out/'controls.json',dict(commit=git(controls,'rev-parse','HEAD'),source=manifest['source_closure']));write(out/'inputs-before.json',inputs);rows=[];passed=False
try:
 for top,job in jobs.items():
  case=out/top.lower();case.mkdir();native=case/'native';result=execute(manifest,['--timelearner-physical-model-evaluate',str(controls/(top+'-job.json')),'--timelearner-output',str(native)],runtime,case/'process',memory_bytes=3*1024**3,maximum_processes=32,maximum_wall_seconds=900,lock_file=b/'locks/worker.lock',cooperative_capture=True);write(case/'process-result.json',result)
  assert result['execution']=='completed' and result['all_processes_closed'] and result['validity']=='valid' and result['runtime_provenance']=='loaded_files_captured',(top,result)
  audit=audit_execution('physical-model-evaluate',native,job);spec,observations=load_physical_model_data_evaluation(native/'evaluation.json');model=load(native/'model.json');metrics=score_physical_model_data_evaluation(spec,observations,model);assert len(observations)==2 and all(o['valid'] and o['complete'] for o in observations) and load(native/'model-after.json')==model
  assert [dict(label=o['label'],spike_count=o['spike_count']) for o in observations]==expected[top];write(case/'audit.json',audit);write(case/'metrics.json',metrics);rows.append(dict(topology=top,model_revision=model['model_revision'],metrics=metrics,execution=load(native/'execution.json')))
 after={n:frozen_digest(Path(n),64*1024**2) for n in inputs};assert after==inputs and source_closure(source)==manifest['source_closure'];write(out/'inputs-after.json',after);passed=True
finally:write(out/'terminal.json',dict(console_DATA_checks_passed=passed,expected_processes=2,expected_observations=4,scientific_worker_admitted=False,scientific_verdict=None))
write(out/'result.json',dict(cases=rows,passed=passed,scientific_verdict=None));print(json.dumps(dict(job=name,passed=passed,controls=git(controls,'rev-parse','HEAD'),processes=len(rows),observations=sum(len(r['metrics']['trials']) for r in rows),scientific_verdict=None)))
