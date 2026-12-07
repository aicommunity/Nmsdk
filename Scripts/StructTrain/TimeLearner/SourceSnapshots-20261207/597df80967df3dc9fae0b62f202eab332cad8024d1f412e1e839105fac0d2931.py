from tl_remote_api_20261130 import *
import importlib.util
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
worker=r'''from pathlib import Path
import ctypes,datetime,gc,hashlib,json,os,shutil,subprocess,sys,time,traceback,uuid
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);A=Path(q['actor']);sys.path.insert(0,str(A));log=(C/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition import _group_closed
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.prepared_physical_repeat import source_for_study
from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_analysis import analyze
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=90)
try:
 assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];api,k=_kernel();whole=api.create_job(None,'Local\\TimeLearnerFourthAnalysis-'+str(uuid.uuid4()));api.check(whole);limits=api.Limits();limits.basic.flags=0x200|0x8;limits.basic.processes=64;limits.job_memory=4*1024**3;api.check(api.set_job(whole,9,ctypes.byref(limits),ctypes.sizeof(limits)));api.check(api.assign(whole,k.GetCurrentProcess()));handle=k.OpenProcess(0x101000,False,os.getpid())
 try:write(C/'owner.json',dict(pid=os.getpid(),**api.identity(handle)))
 finally:k.CloseHandle(handle)
 S=B/'controls'/q['source_fourth'];assert not live(api,k,load(S/'owner.json'));end=load(S/'terminal.json');decl=load(S/'request.json');assert end['execution']=='completed'and end['completed_cases']==14 and len(decl['studies'])==14;O=B/'jobs'/q['job_id'];assert not O.exists();O.mkdir();before=_source_snapshot(A,q['actor_commit']);observed=source_for_study(Path(q['verified_repeat_controls']));baseline=Path(observed['output'])/'native/job.json';rows=[];roots={};control_roots={}
 for i,item in enumerate(decl['studies']):
  name=item['name'];ticks=item['study']['fourth_from_first_ticks'];policy=item['study']['reset_policy'];ref=B/'jobs'/(q['source_matrix']+'-cadence-short-r3-'+('reset'if policy=='reset_per_trial'else'preserve'));root=B/'jobs'/(q['source_fourth']+'-'+name)
  for parent in [ref,root]:
   for p in parent.rglob('owned-process.json'):assert _group_closed(api,k,load(p))
  result=analyze(baseline,ref/'native',root/'native',tick=ticks,reset_policy=policy);assert result['prefix_comparability_verified'];write(O/(name+'-analysis.json'),result);rows.append(result);roots[name]=root;roots['reference-960-'+policy]=ref;control_roots[name]=B/'controls'/root.name;control_roots['reference-960-'+policy]=B/'controls'/ref.name;(C/'progress.json').write_text(json.dumps(dict(completed_cases=i+1,declared_cases=14,current=name))+'\n','utf8');gc.collect()
 write(O/'fourth-history-result.json',dict(kind='timelearner_fourth_history_complete_comparisons',schema_version=1,cases=rows,all14_common_histories_and_prefixes_preserved=True,original_fourth_reference_reused=True,new_native_model_calls=0,new_Train=False,scientific_verdict=None));files={}
 def tree(prefix,root):
  root=Path(root).resolve(strict=True)
  for folder,dirs,names in os.walk(root):
   dirs[:]=[x for x in dirs if x!='.git']
   for name in names:
    if name=='.git':continue
    p=Path(folder)/name;assert not p.is_symlink()and not p.is_junction();files[prefix+'/'+p.relative_to(root).as_posix()]=p
 for name,root in roots.items():
  tree('conditions/'+name,root);tree('condition-controls/'+name,control_roots[name]);loaded=load(root/'process/loaded-files.json')
  for rec in loaded:
   p=Path(rec['path']);assert file_record(p)==rec;files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 matrix=B/'controls'/q['source_matrix'];matrix_decl=load(matrix/'request.json');git_roots={'fourth':S,'archive':C,'repeat':Path(q['verified_repeat_controls']),'original-matrix':matrix}
 for item in matrix_decl['studies']:
  name=item['name'];root=B/'controls'/(q['source_matrix']+'-'+name);expected=load(matrix/(name+'-prepared.json'))['commit'];assert git(root,'rev-parse','HEAD').decode().strip()==expected;git_roots['original-case-'+name]=root;tree('prior-matrix-case-controls/'+name,root)
 for name,root in control_roots.items():git_roots['fourth-case-'+name]=root
 bindings=[]
 for name,root in git_roots.items():
  head=git(root,'rev-parse','HEAD').decode().strip();tracked=git(root,'ls-tree','-r','--name-only','HEAD').decode().splitlines()
  for rel in tracked:
   expected=git(root,'show','HEAD:'+rel);p=root/rel;assert p.read_bytes()==expected
  dest=O/(name+'-controls.bundle');git(root,'bundle','create',str(dest),'HEAD');git(root,'bundle','verify',str(dest));files['control-Git/'+dest.name]=dest;bindings.append(dict(role=name,commit=head,tracked_files=len(tracked),bundle=file_record(dest)))
 write(O/'control-Git-bindings.json',bindings);tree('analysis-result',O) if False else None
 for p in O.glob('*.json'):files['analysis-result/'+p.name]=p
 tree('fourth-declaration',S);tree('archive-declaration',C);tree('verified-repeat-controls',Path(q['verified_repeat_controls']));tree('verified-repeat-primary',observed['output']);tree('verified-repeat-inputs',Path(observed['model_path']).parent);tree('analysis-source',A);runtime=load(next(iter(control_roots.values()))/'runtime.json');SDK=Path(q['sdk']);assert source_closure(SDK)==runtime['source_closure'];tree('SDK-source',SDK);files['runtime-manifest.json']=next(iter(control_roots.values()))/'runtime.json'
 for role in ['compiler','app_ini','executable']:
  rec=runtime[role];p=Path(rec['path']);r=file_record(p);assert all(r[z]==rec[z]for z in('size','sha256'));files['runtime-build/'+role+'-'+p.name]=p
 assert sum(p.stat().st_size for p in files.values())<=32*1024**3 and shutil.disk_usage(B).free>=36*1024**3;bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];needed=(O/'bundle/primary.tar.xz').stat().st_size+(O/'bundle/bundle.json').stat().st_size;assert needed<=2*1024**3 and shutil.disk_usage(archive).free>=16*1024**3+needed;primary=store(O/'bundle/primary.tar.xz',archive);reference=store(O/'bundle/bundle.json',archive);assert _source_snapshot(A,q['actor_commit'])==before;receipt=dict(kind='timelearner_frozen_fourth_history_complete_primary',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],native_conditions=14,reused_reference_conditions=2,all14_common_histories_and_prefixes_preserved=True,per_case_Git_bundles_verified=True,original_33_case_Git_closure_supplemented=True,independent_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=archive/'experiments/2026-11-30'/q['catalogue_name'];write(friendly,receipt);assert load(friendly)==receipt;write(C/'terminal.json',dict(execution='completed',result=file_record(O/'fourth-history-result.json'),catalogue=file_record(friendly),receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(C/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0,no_Native_retry=True));traceback.print_exc();raise
'''
j='classic-nsgen-win8-fourth-analysis-primary-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(worker,feature_version=(3,13));(D/'worker.py').write_text(worker,'utf8');q=dict(job_id=j,base='D:/Projects/TimeLearnerWorker',actor='D:/Projects/TimeLearnerWorker/source-large-observation-calibration-20261130',actor_commit='5b9d6405bd10276372cd9dabb48be0ba950c0de0',sdk='D:/Projects/TimeLearnerWorker/source-native-declared-envelope-fr1564',source_fourth='classic-nsgen-fourth-history-win8-20261130',source_matrix='classic-nsgen-robustness-win8-20261130',verified_repeat_controls='D:/Projects/TimeLearnerWorker/controls/classic-nsgen-robustness-win8-20261130-repeat8',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',catalogue_name='ClassicNsGen-fourth-history-14-native-conditions-Win8-primary-20261130.json',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(h.hidden_dispatch('8',q['base'],j,D,q['actor'],'C:/Python313/python.exe'))
