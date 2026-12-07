from pathlib import Path
import sys,os,json,hashlib,subprocess,datetime,traceback,shutil
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;b=json.loads((C/'bootstrap.json').read_bytes());log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path.insert(0,b['actor'])
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_primary_archive import run
try:
 if file_record(C/'worker.py')['sha256']!=b['worker_sha256']:raise ValueError('BranchNs_primary_preobserver_changed')
 B=Path(b['base']);source='branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201';audit='branch-ns-cpair-full-audit-cohort-win8-20261201';recognition='branch-ns-cpair-recognition-win8-20261201-r2';roots={'source-cold-pair':str(B/'jobs'/source),'full-Train-audit':str(B/'jobs'/audit),'recognition-pair':str(B/'jobs'/recognition)}
 for name in(source,audit,recognition):roots['controls-'+name]=str(B/'controls'/name)
 for role in('asymrm_c1nf','tau_h0_cquarter'):
  for phase in('conversion','threshold'):
   name=recognition+'-'+role+'-'+phase
   for area in('jobs','controls'):roots[area+'-'+name]=str(B/area/name)
   roots['input-'+name]=str(B/'jobs'/(name+'-inputs'))
 api,k=_kernel();files={};owners=[];known=[];source_cases=[];rt=json.loads((B/'jobs'/recognition/'terminal.json').read_bytes());original=json.loads((B/'controls'/recognition/'request.json').read_bytes())
 if rt['execution']!='completed'or not rt['all_native_groups_closed']:raise ValueError('old_BranchNs_recognition_not_complete')
 known.append(file_record(B/'jobs'/recognition/'terminal.json'))
 for prefix,root in roots.items():
  P=Path(root)
  if not P.is_dir():raise ValueError('old_BranchNs_required_root_missing:'+str(P))
  for folder,dirs,names in os.walk(P,followlinks=False):
   dirs[:]=[n for n in dirs if n!='.git']
   for n in dirs+names:
    p=Path(folder)/n
    if p.is_symlink()or p.is_junction():raise ValueError('old_BranchNs_source_alias:'+str(p))
   for n in names:
    p=Path(folder)/n;files[prefix+'/'+p.relative_to(P).as_posix()]=dict(path=str(p),size=p.stat().st_size)
    if n=='owned-process.json':
     owner=json.loads(p.read_bytes())
     if live(api,k,owner):raise ValueError('old_BranchNs_owned_process_still_live:'+str(p))
     owners.append(dict(owner=file_record(p),identity=owner,original_identity_live=False))
 for role in('asymrm_c1nf','tau_h0_cquarter'):
  case=original['cases'][role]
  for key in('execution','package','full_audit','audit_terminal'):
   p=Path(case[key]['path'])
   if file_record(p)!=case[key]:raise ValueError('old_BranchNs_source_binding_changed:'+key)
   known.append(case[key])
  phases=[]
  for phase,p in [('Train',B/'jobs'/source/role/'train/process/result.json')]+[(name,B/'jobs'/recognition/(role+'-'+name)/'process-result.json')for name in('baseline','confirmation','Test')]:
   v=json.loads(p.read_bytes())
   if not v['all_processes_closed']:raise ValueError('old_BranchNs_group_not_closed:'+str(p))
   phases.append(dict(phase=phase,process_result=file_record(p)))
  source_cases.append(dict(profile_id=role,source_training_outcome=case['training_outcome'],completed_boundary=case['completed_boundary'],phases=phases,baseline=rt['baselines'][role],confirmation=rt['confirmations'][role],Test=rt['tests'][role]))
 inventory=dict(kind='timelearner_closed_BranchNs_profile_pair_source_inventory',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=roots,files=files,total_source_bytes=sum(v['size']for v in files.values()),known_bindings=known,owned_processes=owners,source_cases=source_cases,new_Native_calls=0,new_Train=False,concurrent_separate_Train_declaration_memory_bytes=12*1024**3,archive_memory_bytes=2*1024**3,existing_Train_not_modified=True)
 (C/'source-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n','utf8');q=json.loads((C/'archive-template.json').read_bytes());q['inventory']=file_record(C/'source-inventory.json');q['archive_policy']=file_record(C/'external_archive_selected.py');q['archive_marker']=file_record(Path(q['archive_root'])/'archive.root.json');q['data2_marker']=file_record(Path(q['data2_root'])/'data.root.json')
 (C/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
 for args in [('add','request.json','source-inventory.json'),('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Freeze exact old Branch Ns profile pair primary inventory before collection')]:
  p=subprocess.run(['git','-C',str(C),*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
  if p.returncode:raise RuntimeError('primary_preobserver_git:'+p.stderr.decode('utf8',errors='replace')[-2000:])
 run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0,source_files_deleted=False),indent=2)+'\n','utf8');raise
