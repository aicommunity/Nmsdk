from pathlib import Path
import sys,os,json,datetime,threading,time,shutil,traceback,subprocess
sys.dont_write_bytecode=True;source=Path('/home/user/Nmsdk');build=Path('/home/user/Nmsdk-builds/timelearner-sdk-20261126-fn85');out=Path('/home/user/Nmsdk-experiments/branch-a71-baseline-jump12-fp9');log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;done=threading.Event();disk_errors=[]
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,ensure_ascii=False,allow_nan=False);f.write(chr(10));f.flush();os.fsync(f.fileno())
try:
 stat=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();write(out/'owner.json',dict(pid=os.getpid(),start_ticks=stat[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));assert shutil.disk_usage(out).free>=40*1024**3
 sys.path.insert(0,str(source));from Scripts.StructTrain.TimeLearner.runtime import snapshot,source_closure,file_record
 from Scripts.StructTrain.TimeLearner.external_archive import materialize
 from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
 from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
 from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison
 from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as sha
 from Scripts.StructTrain.TimeLearner.contained_process import stop
 from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
 before=source_closure(source);assert before['root']['head']=='02c5d2e161bc05a42b9257ef99d6e68416b9085b';assert json.loads((build/'terminal.json').read_bytes())['source_unchanged']
 runtime=snapshot(source,build/'runtime/NeuroModelerConsole',build/'runtime/NeuroModelerConsole.ini',build/'build/CMakeCache.txt');controls=out/'controls';controls.mkdir();(controls/'.gitattributes').write_bytes(b'* -text\n');write(controls/'runtime.json',runtime);write(controls/'cli.json',inspect_native_cli(runtime,['physical-model-evaluate'],require_file_source=True))
 nas=Path('/mnt/nmsdk-structtrain-archive');cat=nas/'experiments/2026-11-26/Windows8-baseline-source-fn29.json';assert file_record(cat)['sha256']=='652ac27b662a666d0e1499bf172f64cfd5fde02724174f593be99944ee392122';catalog=json.loads(cat.read_bytes())
 for n in ['bundle.json','primary.tar.xz']:materialize(catalog['objects'][n],out/'package'/n,nas)
 reader=restore_native_bundle(out/'package/bundle.json',out/'original');assert reader['archive_members_verified']==14;write(out/'source-restoration.json',reader);model_path=out/'original/model.json';model=json.loads(model_path.read_bytes());oldjob=json.loads((out/'original/job.json').read_bytes());job={k:v for k,v in oldjob.items()if k!='sha256'};job['run_id']='branch-a71-baseline-jump12-fp9';job['trials']=[dict(t,run_id=job['run_id'],trial_id=job['run_id']+'/trial-'+str(i))for i,t in enumerate(oldjob['trials'])];job['sha256']=sha(job);write(out/'job.json',job)
 write(controls/'declaration.json',dict(kind='timelearner_existing_source_linux_runtime_admission',schema_version=1,run_id=job['run_id'],source=str(source),source_closure=before,model=file_record(model_path),job=file_record(out/'job.json'),original_catalog=file_record(cat),minimum_free_bytes=32*1024**3,disk_stop_threshold_bytes=33*1024**3,reserved_output_bytes=8*1024**3,maximum_job_tree_bytes=2*1024**3,threshold=model['threshold'],new_training=False,new_calibration=False));(controls/'driver.py').write_bytes(Path(__file__).read_bytes());subprocess.run(['git','init','-b','codex/branch-a71-baseline-jump12-fp9',str(controls)],check=True,stdout=subprocess.DEVNULL)
 for args in [['add','.'],['-c','user.name=TimeLearner Worker','-c','user.email=timelearner@localhost','commit','-m','Declare existing-source Jump12 runtime admission']]:subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(controls),*args],check=True,stdout=subprocess.DEVNULL)
 def watch_disk():
  while not done.wait(2):
   try:
    free=shutil.disk_usage(out).free;size=sum(p.stat().st_size for p in out.rglob('*')if p.is_file());bad=free<33*1024**3 or size>2*1024**3
    if bad and not disk_errors:disk_errors.append(dict(reason='disk_safety_stop',free_bytes=free,job_tree_bytes=size))
    group=out/'run/process/contained'
    if disk_errors and(group/'request.json').is_file():stop(group)
   except BaseException as e:
    if not disk_errors:disk_errors.append(dict(reason='disk_monitor_error',error=str(e)))
 monitor=threading.Thread(target=watch_disk,name='owned-disk-guard',daemon=True);monitor.start();policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True)
 result=run_job('physical-model-evaluate',out/'job.json',model_path,controls/'runtime.json',out/'run',5400,process_policy=policy,job_source_transport='checked-file-source-v1');done.set();monitor.join(timeout=5);assert not disk_errors,disk_errors;assert result['execution']=='completed'and result['validity']=='valid'
 rows=[]
 with trial_response_comparison(model,physical_data=True)as compare:
  for i in range(8):rows.append(compare(json.loads((out/'original/expected'/('trial-'+str(i)+'.json')).read_bytes()),json.loads((out/'run/native'/('trial-'+str(i)+'.json')).read_bytes())))
 write(out/'response-comparison.json',dict(comparisons=rows,all_eight_waveforms_and_events_preserved=all(x['response_preserved']for x in rows),counts=result['analysis']['metrics']['pooled_counts'],new_training=False,new_calibration=False,scientific_verdict=None));assert all(x['response_preserved']for x in rows);assert before==source_closure(source)
 write(out/'terminal.json',dict(execution='completed',all_eight_waveforms_and_events_preserved=True,counts=result['analysis']['metrics']['pooled_counts'],existing_source_and_resources_used=True,source_unchanged=True,new_training=False,new_calibration=False,disk_guard_errors=disk_errors,free_bytes=shutil.disk_usage(out).free,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),disk_guard_errors=disk_errors));traceback.print_exc();raise
finally:done.set()
