from pathlib import Path
import os,sys,json,hashlib,ast,concurrent.futures,importlib.util
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
spec=importlib.util.spec_from_file_location('declaration',T/'tl-next-inhibition-evaluations-20261203.py');previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
old=T/'win8-branchns-profile-pair-primary-20261203-r1-controls'
worker=r'''from pathlib import Path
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
   if time.monotonic()-begun>1200:raise ValueError('declared_recognition_not_closed_yet')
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
  for phase in ('conversion','threshold'):
   name=j+'-'+role+'-'+phase
   if not(B/'jobs'/name).is_dir():
    if phase=='conversion':raise ValueError('native_conversion_missing')
    continue
   for label,path in [('job',B/'jobs'/name),('controls',B/'controls'/name),('inputs',B/'jobs'/(name+'-inputs'))]:roots[role+'/'+phase+'-'+label]=str(path)
  source_cases.append(dict(case_id=role,source_Train_job=row['source_job'],training_outcome=case['training_outcome'],completed_boundary=case['completed_boundary'],source_model_revision=case['model_revision'],baseline=term['baselines'][role],proposal=term['proposals'][role],confirmation=term['confirmations'].get(role),Test=term['tests'][role],protocol=term['protocol'],independent_holdout=False))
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
'''
ast.parse(worker,feature_version=(3,10))
cases14=[dict(case_id='Branch-Ns-Gen-both',source_job='Win14-inhibition-Branch-Ns-Gen-both-20261203-r2',audit_job='win14-inhibition-branch-ns-retained-audit-20261203-r1',recognition_job='win14-inhibition-branchns-both-recognition-20261203-r1'),dict(case_id='Branch-Ns-Gen-next_segment',source_job='Win14-inhibition-Branch-Ns-Gen-nextseg-20261203-r1',audit_job='win14-inhibition-branchns-nextseg-recognition-20261203-r1-audit',recognition_job='win14-inhibition-branchns-nextseg-recognition-20261203-r2',retained_refused_preparations=['win14-inhibition-branchns-nextseg-recognition-20261203-r1'])]
cases8=[dict(case_id='Branch-Rs-Gen-both',source_job='win8-inhibition-branch-rs-gen-both-20261203-r1',audit_job='win8-inhibition-branchrs-both-recognition-20261203-r1-audit',recognition_job='win8-inhibition-branchrs-both-recognition-20261203-r2',retained_refused_preparations=['win8-inhibition-branchrs-both-recognition-20261203-r1'])]
def one(src,cases):
 q=dict(base=src['base'],actor=src['base']+'/source-single-recognition-ec6877dc31d5-20261203',actor_commit=previous.EC,cases=cases,job_id='win'+src['ip']+'-inhibition-retained-scientific-primary-20261203-r1',catalogue_relative_path='experiments/2026-12-03/Win'+src['ip']+'-inhibition-retained-scientific-primary-20261203.json');D=T/(q['job_id']+'-prepare-controls');D.mkdir();(D/'worker.py').write_bytes(worker.encode());q['worker_sha256']=hashlib.sha256(worker.encode()).hexdigest();(D/'bootstrap.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for n in ('archive-template.json','external_archive_selected.py'):(D/n).write_bytes((old/n).read_bytes())
 (D/'start-hidden-python-task.ps1').write_bytes(previous.starter)
 launch=dict(kind='timelearner_hidden_python_task',schema_version=1,task_name='TimeLearner-'+q['job_id']+'-prepare',python_executable=src['python'],worker_script=q['base']+'/controls/'+q['job_id']+'-prepare/worker.py',worker_sha256=q['worker_sha256'],working_directory=q['actor'],controller_user=src['user'],maximum_wall_seconds=9000);(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8')
 p=pack_controls(D,'Preserve complete new inhibition Train/audit/Test primary externally; no Native');p.update(base=q['base'],job_id=q['job_id']);r=remote(q['job_id']+'-dispatch',src['ip'],previous.dispatch.replace('PAYLOAD',repr(p)),py=src['python']+' -X utf8',timeout=55);(T/(q['job_id']+'-dispatch.json')).write_text(json.dumps(dict(dispatch=r,bootstrap=q),indent=2),'utf8');return r
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
  for f in concurrent.futures.as_completed([ex.submit(one,src,cases)for src,cases in zip(previous.configs,[cases14,cases8])]):
   try:print(json.dumps(f.result()))
   except Exception as e:print(repr(e))
