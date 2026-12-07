from pathlib import Path
import sys,os,json,subprocess,threading,shutil,traceback,datetime
sys.dont_write_bytecode=True
spec_path=Path(sys.argv[1]);spec=json.loads(spec_path.read_bytes());out=Path(spec['output']);out.mkdir();actor=Path(spec['actor']);source=Path('/home/user/Nmsdk');sys.path.insert(0,str(actor));log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;done=threading.Event();current_group=[None];guard_errors=[]
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,create_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_history import declare_job,condition
from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_analysis import analyze
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job
from Scripts.StructTrain.TimeLearner.trial_response_comparison import trial_response_comparison

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def git(p,*args):
 r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(p),*args],capture_output=True,text=True,timeout=180);assert r.returncode==0,(args,r.stderr);return r.stdout.strip()
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')));assert shutil.disk_usage(out).free>=spec['minimum_initial_free_bytes'];assert int(next(x.split()[1]for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))*1024>=12*1024**3;write(out/'actor-snapshot-before.json',_source_snapshot(actor,'73268d4d1c7169e2d8ab62b764e80568d0a0eb03'));runtime_path=Path(spec['runtime']);runtime=load(runtime_path);assert runtime['source_closure']==source_closure(source);assert all(not x['status']for x in runtime['source_closure'].values());write(out/'source-closure-before.json',source_closure(source));write(out/'specification.json',spec)
 if spec['source_mode']=='mounted_canonical_archive':
  from Scripts.StructTrain.TimeLearner.external_archive import materialize
  nas=Path('/mnt/nmsdk-structtrain-archive');cp=nas/'experiments/2026-11-27/Elder-Classic-r3-fourth-source-fr39.json';r=file_record(cp);assert(r['size'],r['sha256'])==(12491,'826937973fb81a1676af488f43cad494e187ef7d69dbd84a46437a79a07608c4');catalog=load(cp);package=out/'source-package';package.mkdir()
  for n,r in catalog['objects'].items():materialize(r,package/n,nas)
  write(out/'source-catalog.json',catalog)
 else:
  package=Path(spec['source_package']);cp=package/'source-catalog.json';r=file_record(cp);assert(r['size'],r['sha256'])==(12491,'826937973fb81a1676af488f43cad494e187ef7d69dbd84a46437a79a07608c4');catalog=load(cp);write(out/'source-catalog.json',catalog)
 for n,r in catalog['objects'].items():
  actual=file_record(package/n);assert(actual['size'],actual['sha256'])==(r['bytes'],r['sha256'])
 restoration=restore_native_bundle(package/'bundle.json',out/'original',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==179;write(out/'source-restoration.json',restoration);original=out/'original';base=load(original/'source-long0-job.json');model=base['source_model_data'];assert model['model_revision']=='2783e83684eef31e0a258e271e0c2c3acf30a9a9ab175fc20632577b5b9028a6'and model['configuration']['model']['branch']is False and model['threshold']==0.023252703356543683;write(out/'immutable-model.json',model);model_path=out/'immutable-model.json';model_record=file_record(model_path)
 for item in load(original/'actual-loaded-files.json'):
  r=item['record'];actual=file_record(original/item['primary_member']);assert(actual['sha256'],actual['size'])==(r['sha256'],r['size'])
 early=load(original/'cases/short-r3-preserve/run/native/trial-5.json');assert early['complete']and early['label']=='target'and any(t<early['relative_stimulus_times'][3]for t in early['relative_spike_times']);write(out/'observed-source-early-events.json',dict(spikes=early['relative_spike_times'],stimuli=early['relative_stimulus_times'],source_complete=True));controls=out/'controls';controls.mkdir();(controls/'.gitattributes').write_text('* -text\n');prepared=[]
 for tick in [960,spec['fourth_tick']]:
  for suffix,policy in [('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')]:
   role=('reference-'if tick==960 else't'+str(tick)+'-')+suffix;directory=out/role;directory.mkdir();name='classic-fourth-'+role+'-'+spec['worker']+'-'+spec['id'];job,design=declare_job(base,name,fourth_from_first_ticks=tick,reset_policy=policy);assert job['source_model_data']==model
   if tick==960:
    archived=load(original/'cases'/('short-r3-'+suffix)/'run/native/job.json');expected,_=declare_job(base,archived['run_id'],fourth_from_first_ticks=960,reset_policy=policy);assert expected==archived,'reference_declaration_differs_from_retained_Elder_case'
   write(directory/'job.json',job);write(directory/'design.json',design);binding=condition(job,design,runtime,threshold=model['threshold']);write(directory/'condition.json',binding);prepared.append(dict(role=role,job=file_record(directory/'job.json'),condition_fingerprint=binding['condition_fingerprint'],tick=tick,policy=policy))
 write(controls/'preregistration.json',dict(kind='timelearner_Classic_common5_changed_fourth_preregistration',schema_version=1,worker=spec['worker'],coordinator=file_record(Path(__file__)),operator_commit='73268d4d1c7169e2d8ab62b764e80568d0a0eb03',source_catalog=dict(relative_path='experiments/2026-11-27/Elder-Classic-r3-fourth-source-fr39.json',bytes=12491,sha256='826937973fb81a1676af488f43cad494e187ef7d69dbd84a46437a79a07608c4'),source_model=model_record,model_revision=model['model_revision'],fixed_threshold=model['threshold'],runtime=file_record(runtime_path),cases=prepared,leading_impulse_ticks=[0,160,480],changed_fourth_tick=spec['fourth_tick'],reference_fourth_tick=960,common_prior_complete_trials=5,required_all16_reference_full_responses_equal_Elder=True,changed_case_requires_reference_gate=True,Train=False,retarget=False,calibration=False,independent_holdout=False,expected_response_counts=None,scientific_verdict=None));git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local');git(controls,'add','.gitattributes','preregistration.json');git(controls,'commit','-qm','Preregister frozen Classic fourth-impulse intervention after observed early output');write(out/'controls-git.json',dict(head=git(controls,'rev-parse','HEAD')))
 def guard():
  while not done.wait(2):
   try:
    free=shutil.disk_usage(out).free;size=sum(p.stat().st_size for p in out.rglob('*')if p.is_file())
    if (free<spec['stop_before_free_bytes']or size>8*1024**3)and not guard_errors:guard_errors.append(dict(reason='disk_guard',free_bytes=free,job_bytes=size))
    q=current_group[0]
    if guard_errors and q is not None and(q/'request.json').exists():stop(q)
   except BaseException as e:
    if not guard_errors:guard_errors.append(dict(reason='disk_guard_error',error=str(e)))
 threading.Thread(target=guard,daemon=True).start();process_policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',memory_bytes=8*1024**3,tasks=64,cooperative_capture=True);results=[];references=[]
 for row in prepared:
  assert not guard_errors and file_record(model_path)==model_record and source_closure(source)==runtime['source_closure'];directory=out/row['role'];assert file_record(directory/'job.json')==row['job'];current_group[0]=directory/'run/process/contained';write(directory/'started.json',dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()));r=run_job('physical-model-evaluate',directory/'job.json',model_path,runtime_path,directory/'run',7200,process_policy=process_policy,job_source_transport='checked-file-source-v1');assert r['execution']=='completed'and r['validity']=='valid'and r['analysis']['frozen_model_verified']and inspect(current_group[0])['all_processes_closed']and not guard_errors
  if row['tick']==960:
   suffix='reset'if row['policy']=='reset_per_trial'else'preserve';old=original/'cases'/('short-r3-'+suffix)/'run/native';comparisons=[]
   with trial_response_comparison(model,physical_data=True)as compare:
    for i in range(8):comparisons.append(compare(load(old/('trial-'+str(i)+'.json')),load(directory/'run/native'/('trial-'+str(i)+'.json'))))
   assert all(x['response_preserved']for x in comparisons),'actual_Classic_reference_changed_on_receiving_runtime';write(directory/'all8-response-comparisons.json',comparisons);references.extend(comparisons)
  else:
   assert len(references)==16 and all(x['response_preserved']for x in references);suffix='reset'if row['policy']=='reset_per_trial'else'preserve';a=analyze(original/'source-long0-job.json',out/('reference-'+suffix)/'run/native',directory/'run/native',tick=row['tick'],reset_policy=row['policy']);assert a['prefix_comparability_verified'];write(directory/'scientific-analysis.json',a)
  results.append(dict(role=row['role'],counts=r['analysis']['metrics']['pooled_counts'],tick=row['tick'],policy=row['policy']));write(directory/'terminal.json',dict(execution='completed',validity='valid',counts=r['analysis']['metrics']['pooled_counts'],model_revision=model['model_revision'],source_model_unchanged=True,scientific_verdict=None));current_group[0]=None
 done.set();assert not guard_errors and file_record(model_path)==model_record and source_closure(source)==runtime['source_closure'];write(out/'actor-snapshot-after.json',_source_snapshot(actor,'73268d4d1c7169e2d8ab62b764e80568d0a0eb03'));write(out/'native-terminal.json',dict(execution='completed',cases=results,all32_observations_complete=True,all16_reference_full_responses_preserved=True,both_changed_cases_prefix_comparable=True,model_revision=model['model_revision'],threshold=model['threshold'],new_training=False,calibration=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',native_cases=4,observations=32,primary_collection_pending=True,independent_readback_pending=True,visual_review_pending=True))
except BaseException as e:
 done.set();write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),guard_errors=guard_errors));traceback.print_exc();raise

