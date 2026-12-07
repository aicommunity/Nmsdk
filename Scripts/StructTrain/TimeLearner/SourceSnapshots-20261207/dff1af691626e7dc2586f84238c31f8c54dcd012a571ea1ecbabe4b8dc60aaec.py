from pathlib import Path
import sys,os,json,traceback,datetime,ctypes,hashlib
sys.dont_write_bytecode=True
base=Path('D:/Projects/TimeLearnerWorker');actor=base/'source-explicit-worker-root-fn13';control=base/'controls/branch-a71-baseline-launch-fn20';run_id='branch-a71-crosshost-baseline-win8-fn20';head='8f75611fcfd97ead6c6190a5e9bc9dd0853356e6';sys.path.insert(0,str(actor))
log=(control/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(path,value):
 with path.open('x',encoding='utf-8',newline='\n')as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;values=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(v)for v in values]);write(control/'owner.json',dict(pid=os.getpid(),creation_filetime=str(values[0].value),task='TimeLearner-Branch-a71-baseline-win8-fn20'))
 from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
 from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 from Scripts.StructTrain.TimeLearner.prepared_physical_study import _actor
 from Scripts.StructTrain.TimeLearner import prepared_physical_evaluation as evaluation
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 # Verify the executing checkout using its own production source checker.
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 _source_snapshot(actor,head)
 source=base/'jobs/branch-a71-source-fn19';expect={'bundle.json':(2477,'162106e4c5864dd4fe0139247ee63b9e75fda8c703ba30dbf3971ce85af7ad05'),'primary.tar.xz':(553876,'21c4b3effb9913b9b4c23efe968cf5f40620ddaa3b7f7e34bac60c9df79eea8a')}
 for n,(size,sha)in expect.items():assert(source/n).stat().st_size==size and hashlib.sha256((source/n).read_bytes()).hexdigest()==sha
 restored=source/'restored';restoration=restore_native_bundle(source/'bundle.json',restored);assert restoration['archive_members_verified']==14;write(control/'source-restoration.json',restoration)
 manifest=json.loads((base/'controls/windows8-bootstrap-fn8/runtime.json').read_bytes());manifest['windows_backend']=file_record(actor/'Scripts/StructTrain/TimeLearner/windows_process.py');manifest['build_flags']['windows_backend_sha256']=manifest['windows_backend']['sha256'];manifest['build_flags']['python_tool_root']=head;manifest['build_flags']['role']='actual_Windows8_Branch_a71_crosshost_baseline';manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);verify_runtime(manifest);write(control/'runtime.json',manifest)
 original=json.loads((restored/'job.json').read_bytes());job={k:v for k,v in original.items()if k not in ('sha256','source_model_data')};job['run_id']=run_id;job['trials']=[dict(t,run_id=run_id,trial_id=run_id+'/trial-'+str(i))for i,t in enumerate(original['trials'])]
 plan=dict(kind='timelearner_prepared_physical_evaluation_plan',schema_version=3,worker_root=str(base),job_id=run_id,source_data=file_record(restored/'model.json'),runtime_manifest=file_record(control/'runtime.json'),sdk_source=manifest['windows_source_root'],worker_origin=dict(root_commit=head,path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',sha256=file_record(Path(evaluation.__file__))['sha256']),job=job,execution_limits=dict(memory_bytes=8*1024**3,maximum_wall_seconds=5400));write(control/'plan.json',plan)
 prepared=evaluation.prepare(control/'plan.json');write(control/'prepared.json',dict(controls=str(prepared),root=head,source_model='a71ae5270f9c8fe9c03bc479e473b3d08ea9e798bf134c32ad8aa559a2e34d8a',runtime_fingerprint=manifest['runtime_fingerprint'],complete_trials_expected=8));evaluation.run(prepared)
 out=base/'jobs'/run_id;terminal=json.loads((out/'terminal.json').read_bytes());model=json.loads((restored/'model.json').read_bytes());rows=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):
   expected=json.loads((restored/'expected'/('trial-'+str(i)+'.json')).read_bytes());observed=json.loads((out/'native'/('trial-'+str(i)+'.json')).read_bytes());rows.append(compare(expected,observed))
 result=dict(kind='timelearner_Windows8_Branch_a71_crosshost_baseline',schema_version=1,execution='completed',model_revision=terminal['model_revision'],threshold=terminal['threshold'],counts=terminal['counts'],complete_observations=terminal['complete_observations'],comparison_source='Branch32/r0-long-reset from independently restored full primary',comparisons=rows,all_eight_waveforms_and_events_preserved=all(r['response_preserved']for r in rows),absolute_tolerance=1e-12,new_training=False,new_calibration=False,worker_root=str(base),runtime_fingerprint=manifest['runtime_fingerprint'],scientific_verdict=None,utc=datetime.datetime.now(datetime.timezone.utc).isoformat());write(control/'crosshost-comparison.json',result);assert result['all_eight_waveforms_and_events_preserved'];write(control/'controller-terminal.json',dict(execution='completed',crosshost_baseline_verified=True,followup_not_started=True,source_actor_root=head,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:
 write(control/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));traceback.print_exc();raise