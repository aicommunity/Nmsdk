from pathlib import Path
import sys,os,json,datetime,subprocess,time,threading,shutil,traceback
sys.dont_write_bytecode=True;source=Path('/home/user/Nmsdk');actor=Path('/home/user/Nmsdk-operators/primary-audit-fp37');out=Path('/home/user/Nmsdk-experiments/branch-fourth-history-jump12-fq2');commit='07326ccee9756f03e22de4456f0649345faef950';log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;done=threading.Event();current_group=[None];disk_errors=[]
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
def git(root,*args):
 r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(root),*args],capture_output=True,text=True,timeout=300,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'));assert r.returncode==0,(args,r.stderr);return r.stdout.strip()
try:
 stat=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=stat[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));assert shutil.disk_usage(out).free>=40*1024**3;baseline=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-jump12-fp9');assert json.loads((baseline/'terminal.json').read_bytes())['all_eight_waveforms_and_events_preserved'];assert not git(source,'status','--porcelain=v1','--untracked-files=all');assert git(actor,'rev-parse','HEAD')==commit and not git(actor,'status','--porcelain=v1','--untracked-files=all','--ignore-submodules=all');sys.path.insert(0,str(actor))
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
 from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
 from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_history import declare_job,condition
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 _source_snapshot(actor,commit);assert inspect(Path('/home/user/Nmsdk-experiments/repaired-q3-full-primary-audit-fp40/process/contained'))['all_processes_closed'];assert inspect(baseline/'run/process/contained')['all_processes_closed'];closure=source_closure(source);runtime_path=baseline/'controls/runtime.json';runtime=json.loads(runtime_path.read_bytes());assert runtime['source_closure']==closure;model_path=baseline/'original/model.json';model=json.loads(model_path.read_bytes());original=json.loads((baseline/'run/native/job.json').read_bytes());
 from Scripts.StructTrain.TimeLearner.external_archive import materialize
 nas=Path('/mnt/nmsdk-structtrain-archive');reference_catalog=json.loads((nas/'experiments/2026-11-26/Branch-r3-reference-fp23.json').read_bytes())
 for n,r in reference_catalog['objects'].items():materialize(r,out/'reference-package'/n,nas)
 reader=restore_native_bundle(out/'reference-package/bundle.json',out/'reference');assert reader['archive_members_verified']==20;assert json.loads((out/'reference/model.json').read_bytes())==model;write(out/'reference-restoration.json',reader);prepared=[]
 for tick in (800,880):
  for suffix,policy in [('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')]:
   name='t'+str(tick)+'-'+suffix;case=out/name;case.mkdir();job,design=declare_job(original,'branch-fourth-'+name+'-jump12-fq2',fourth_from_first_ticks=tick,reset_policy=policy);binding=condition(job,design,runtime,threshold=model['threshold']);write(case/'job.json',job);write(case/'design.json',design);write(case/'condition.json',binding);prepared.append(dict(name=name,job=file_record(case/'job.json'),condition_fingerprint=binding['condition_fingerprint'],policy=policy,tick=tick))
 write(out/'prepared.json',dict(cases=prepared,operator_commit=commit,source_model=file_record(model_path),source_runtime=file_record(runtime_path),new_training=False,new_calibration=False,native_not_started=True));write(out/'waiting.json',dict(reason='waiting_for_two_reference_cases_all16_full_response_comparisons',receipt=str(out/'reference-admission.json'),maximum_wait_seconds=7200));start=time.monotonic()
 while not(out/'reference-admission.json').is_file():
  assert time.monotonic()-start<7200,'reference_wait_timeout';assert not(out/'cancel.request').exists(),'cancelled_before_native';time.sleep(10)
 admission=json.loads((out/'reference-admission.json').read_bytes());assert admission['kind']=='timelearner_fourth_history_reference_admission'and admission['compared_full_observations']==16 and admission['all16_full_responses_preserved']and admission['model_revision']==model['model_revision']and admission['threshold']==model['threshold'];write(out/'accepted-reference.json',dict(record=file_record(out/'reference-admission.json'),admission=admission))
 def guard():
  while not done.wait(2):
   try:
    free=shutil.disk_usage(out).free;size=sum(f.stat().st_size for f in out.rglob('*')if f.is_file())
    if (free<33*1024**3 or size>8*1024**3)and not disk_errors:disk_errors.append(dict(reason='disk_safety_stop',free_bytes=free,job_tree_bytes=size))
    group=current_group[0]
    if disk_errors and group is not None and(group/'request.json').is_file():stop(group)
   except BaseException as e:
    if not disk_errors:disk_errors.append(dict(reason='disk_guard_error',error=str(e)))
 monitor=threading.Thread(target=guard,daemon=True);monitor.start();policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True);results=[]
 for case_record in prepared:
  assert not disk_errors;case=out/case_record['name'];assert file_record(case/'job.json')==case_record['job'];write(case/'started.json',dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));current_group[0]=case/'run/process/contained';result=run_job('physical-model-evaluate',case/'job.json',model_path,runtime_path,case/'run',5400,process_policy=policy,job_source_transport='checked-file-source-v1');assert result['execution']=='completed'and result['validity']=='valid'and not disk_errors;comparisons=[];suffix='reset'if case_record['policy']=='reset_per_trial'else 'preserve'
  with trial_response_comparison(model,physical_data=True)as compare:
   for i in range(5):comparisons.append(compare(json.loads((out/'reference'/('r3-short-'+suffix)/'expected'/('trial-'+str(i)+'.json')).read_bytes()),json.loads((case/'run/native'/('trial-'+str(i)+'.json')).read_bytes())))
  assert all(x['response_preserved']for x in comparisons),'common_five_pattern_history_changed';probe=json.loads((case/'run/native/trial-5.json').read_bytes());times=probe['stimulus_times'];assert all(abs((times[i]-times[0])-expected)<=1e-12 for i,expected in enumerate([0.,.08,.24]));record=dict(execution='completed',counts=result['analysis']['metrics']['pooled_counts'],condition_fingerprint=case_record['condition_fingerprint'],five_complete_common_history_responses_preserved=True,common_history_comparisons=comparisons,actual_probe_input_times=times,full_probe_prefix_before_differing_fourth_analysis_pending=True,model_frozen=True,new_training=False,new_calibration=False,scientific_verdict=None);write(case/'result.json',record);results.append(record);assert closure==source_closure(source);_source_snapshot(actor,commit)
 done.set();monitor.join(timeout=5);write(out/'terminal.json',dict(execution='completed',cases=4,full_observations=32,all_common_histories_preserved=True,all_models_frozen=True,classification_summaries=[x['counts']for x in results],probe_prefix_analysis_pending=True,new_training=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),disk_guard_errors=disk_errors));traceback.print_exc();raise
finally:done.set()
