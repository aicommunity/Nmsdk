from pathlib import Path
import json,sys,datetime,os
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-report-cache-timing-4188fa7749db-20261201';sys.path.insert(0,str(A));job='win8-fast3-retained2-recognition-20261203';C=B/'controls'/job;O=B/'jobs'/job
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
api,k=_kernel();terminal=json.loads((O/'terminal.json').read_bytes());main=json.loads((C/'owner.json').read_bytes());assert terminal['execution']=='completed'and terminal['all_native_groups_closed']and not live(api,k,main)
roots={'controls/'+job:str(C)};roots.update({'jobs/'+p.name:str(p)for p in (B/'jobs').glob(job+'*')if p.is_dir()});cases=[];bindings=[file_record(O/'terminal.json'),file_record(C/'owner.json')];timings={}
for role in ['Classic-Rs-2000Hz','Branch-Rs-2000Hz']:
 phases=[]
 for phase in ['baseline','confirmation','Test']:
  D=O/(role+'-'+phase);t=json.loads((D/'terminal.json').read_bytes());result=json.loads((D/'process-result.json').read_bytes());assert result['all_processes_closed']and t['execution']=='completed'and t['frozen_model_verified'];row=dict(phase=phase,counts=t['counts'],threshold=t['effective_threshold'],model_revision=t['model_revision'],physical_data=t['source_DATA'],process_result=file_record(D/'process-result.json'),native_execution=t['native_execution'],native_member_prefix='jobs/'+job+'/'+role+'-'+phase+'/native');phases.append(row);bindings.extend([file_record(D/'terminal.json'),row['process_result'],row['native_execution'],row['physical_data']])
 # Read actual target timings without claiming full independent primary re-analysis.
 p=O/(role+'-Test')/'native/trial-0.json';obs=json.loads(p.read_bytes());timings[role]=dict(observation=file_record(p),keys=list(obs),time_fields={k:obs[k]for k in ['label','sample_id','complete','spike_times','stimulus_times','stimulus_timestamps','stimulus_events','model_revision']if k in obs})
 assert phases[1]['threshold']==phases[2]['threshold']and phases[1]['model_revision']==phases[2]['model_revision'];cases.append(dict(ID=role,phases=phases,training_outcome='budget_exhausted',completed_boundary=False,independent_holdout=False))
files={};owners=[dict(owner=file_record(C/'owner.json'),identity=main,original_identity_live=False)];total=0
for prefix,directory in roots.items():
 root=Path(directory);assert root.resolve(strict=True)==root and not root.is_symlink()and not root.is_junction()
 for current,dirs,names in os.walk(root,followlinks=False):
  dirs[:]=[n for n in dirs if n!='.git'];assert all(not(Path(current)/n).is_symlink()and not(Path(current)/n).is_junction()for n in dirs)
  for name in names:
   p=Path(current)/name;assert not p.is_symlink()and not p.is_junction();size=p.stat().st_size;key=prefix+'/'+p.relative_to(root).as_posix();assert key not in files;files[key]=dict(path=str(p),size=size);total+=size
   if name=='owned-process.json':
    owner=json.loads(p.read_bytes());now=live(api,k,owner);assert now is False;owners.append(dict(owner=file_record(p),identity=owner,original_identity_live=now))
assert 0<len(files)<=24000 and total<=24*1024**3
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=roots,files=files,total_source_bytes=total,known_bindings=bindings,owned_processes=owners,source_cases=cases,main_terminal=terminal,target_Test_timing=timings,new_Native_calls=0)))
