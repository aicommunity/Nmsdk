from pathlib import Path
import sys,os,json,hashlib,subprocess,datetime,traceback,shutil,time
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,b['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_primary_archive import run
def save(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def git(D,*args):
 p=subprocess.run(['git','-C',str(D),*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
 if p.returncode:raise RuntimeError('primary_git:'+p.stderr.decode('utf8',errors='replace')[-1000:])
 return p.stdout
try:
 if file_record(C/'worker.py')['sha256']!=b['worker_sha256']:raise ValueError('inhibition_primary_preobserver_changed')
 B=Path(b['base']);api,k=_kernel();begun=time.monotonic();roots={};known=[];source_cases=[]
 for row in b['cases']:
  role=row['case_id'];j=row['recognition_job'];O=B/'jobs'/j;RC=B/'controls'/j
  while not(O/'terminal.json').is_file()or live(api,k,json.loads((RC/'owner.json').read_bytes())):
   if time.monotonic()-begun>b['maximum_wait_seconds']:raise ValueError('declared_recognition_not_closed_yet')
   time.sleep(5)
  term=json.loads((O/'terminal.json').read_bytes());rq=json.loads((RC/'request.json').read_bytes());assert term['execution']=='completed'and term['all_native_groups_closed']and term['source_training_outcomes_unchanged']
  case=rq['cases'][role]
  for key in ('execution','package','full_audit','audit_terminal','process','owner'):
   rec=case[key]
   if file_record(Path(rec['path']))!=rec:raise ValueError('closed_inhibition_binding_changed:'+key)
   known.append(rec)
  Train=B/'jobs'/row['source_job'];AC=B/'controls'/row['audit_job'];AO=B/'jobs'/row['audit_job']
  for label,p in [('source-train',Train),('source-train-controls',B/'controls'/row['source_job']),('full-Train-audit',AO),('full-Train-audit-controls',AC),('recognition',O),('recognition-controls',RC),('recognition-preparation',B/'controls'/(j+'-prepare'))]:roots[role+'/'+label]=str(p)
  for previous_job in row.get('retained_refused_preparations',[]):
   roots[role+'/refused-preparation-'+previous_job]=str(B/'controls'/(previous_job+'-prepare'))
   if (B/'controls'/previous_job).is_dir():roots[role+'/refused-unstarted-controls-'+previous_job]=str(B/'controls'/previous_job)
  for previous_train in row.get('retained_refused_Train_preparations',[]):
   roots[role+'/prior-Train-controls-'+previous_train]=str(B/'controls'/previous_train)
   if (B/'jobs'/previous_train).is_dir():roots[role+'/prior-Train-preparation-'+previous_train]=str(B/'jobs'/previous_train)
  for phase in ('conversion','threshold'):
   name=j+'-'+role+'-'+phase
   if not(B/'jobs'/name).is_dir():
    if phase=='conversion':raise ValueError('native_conversion_missing')
    continue
   for label,path in [('job',B/'jobs'/name),('controls',B/'controls'/name),('inputs',B/'jobs'/(name+'-inputs'))]:roots[role+'/'+phase+'-'+label]=str(path)
  phase_records=[dict(phase='Train',process_result=file_record(Train/'train/process/result.json'))]
  for phase_name in ('baseline','confirmation','Test'):
   proc=O/(role+'-'+phase_name)/'process-result.json'
   if proc.exists():
    value=json.loads(proc.read_bytes())
    if not value['all_processes_closed']:raise ValueError('retained_scientific_phase_not_closed')
    phase_records.append(dict(phase=phase_name,process_result=file_record(proc)))
  source_cases.append(dict(phases=phase_records,case_id=role,source_Train_job=row['source_job'],training_outcome=case['training_outcome'],completed_boundary=case['completed_boundary'],source_model_revision=case['model_revision'],baseline=term['baselines'][role],proposal=term['proposals'][role],confirmation=term['confirmations'].get(role),Test=term['tests'][role],protocol=term['protocol'],independent_holdout=False))
 for name in b['retained_archive_wait_refusals']:roots['publisher-wait-refusal-'+name]=str(B/'controls'/(name+'-prepare'))
 files={};owners=[]
 for prefix,path in roots.items():
  P=Path(path)
  if not P.is_dir():raise ValueError('inhibition_archive_root_missing:'+path)
  for folder,dirs,names in os.walk(P,followlinks=False):
   dirs[:]=[n for n in dirs if n!='.git']
   for n in dirs+names:
    p=Path(folder)/n
    if p.is_symlink()or p.is_junction():raise ValueError('inhibition_archive_alias:'+str(p))
   for n in names:
    p=Path(folder)/n;files[prefix+'/'+p.relative_to(P).as_posix()]=dict(path=str(p),size=p.stat().st_size)
    if n=='owned-process.json':
     owner=json.loads(p.read_bytes())
     if live(api,k,owner):raise ValueError('inhibition_archive_live_identity:'+str(p))
     owners.append(dict(owner=file_record(p),identity=owner,original_identity_live=False))
 CC=B/'controls'/b['job_id'];CC.mkdir();(CC/'.gitattributes').write_bytes(b'* -text\n');shutil.copyfile(C/'external_archive_selected.py',CC/'external_archive_selected.py')
 inventory=dict(kind='timelearner_closed_inhibition_scientific_primary_inventory',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=roots,files=files,total_source_bytes=sum(v['size']for v in files.values()),known_bindings=known,owned_processes=owners,source_cases=source_cases,new_Native_calls=0,new_Train=False,source_training_outcomes_preserved=True)
 save(CC/'source-inventory.json',inventory);q=json.loads((C/'archive-template.json').read_bytes());q.update(job_id=b['job_id'],worker_root=str(B),actor=b['actor'],actor_commit=b['actor_commit'],output_root=str(B/'jobs'/b['job_id']),worker_sha256=file_record(Path(b['actor'])/'Scripts/StructTrain/TimeLearner/windows_closed_primary_archive.py')['sha256'],catalogue_relative_path=b['catalogue_relative_path'],inventory=file_record(CC/'source-inventory.json'),archive_policy=file_record(CC/'external_archive_selected.py'));q['archive_marker']=file_record(Path(q['archive_root'])/'archive.root.json');q['data2_marker']=file_record(Path(q['data2_root'])/'data.root.json');save(CC/'request.json',q)
 for args in [('init','-q'),('add','.'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Freeze complete retained inhibition Train/audit/recognition bytes before external publication')]:git(CC,*args)
 save(C/'prepared-archive.json',dict(control_commit=git(CC,'rev-parse','HEAD').decode().strip(),request=file_record(CC/'request.json'),source_members=len(files),expanded_source_bytes=inventory['total_source_bytes'],new_Native_calls=0))
 run(CC/'request.json')
except BaseException as e:
 save(C/'bootstrap-failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,source_files_deleted=False));raise
