from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
v=json.loads((T/'tl-last-Classic-final-all-source-roots-20261205.json').read_bytes());last=Path(v['roots']['5']).name
terminal=v['terminals'][last];assert terminal['execution']=='completed'and terminal['complete_observations']==16
baseline_job=Path(v['roots']['2']).name;base=v['terminals'][baseline_job]
job='Jump12-final-ClassicNs-Fast3-DATA4-diagnostic24-primary-20261205-r1';C=T/(job+'-controls');assert not C.exists();C.mkdir()
raw=(T/'tl_final_ClassicNsFast_evaluation_primary_worker_20261205.py').read_bytes();ast.parse(raw,feature_version=(3,10));(C/'worker.py').write_bytes(raw)
def load(n):return json.loads((R/'Docs/StructTrain/TimeLearner'/n).read_bytes())
dependencies=dict(interrupted_source=load('FinalClassicNsFast3InterruptedExport-20261205.json'),source_archives=load('NativeSDKSourceCataloguesAccepted-20261205.json'),evaluation_runtime=load('FinalClassicNsFast3InterruptedExport-20261205.json').get('native_import'))
(C/'dependencies.json').write_text(json.dumps(dependencies,ensure_ascii=False,indent=2)+'\n','utf8')
labels=['import-metadata','identity-import','baseline-evaluation','threshold-metadata','threshold-native','confirmation-and-Test'];roots={labels[int(k)]:x for k,x in v['roots'].items()}
cases=[]
for ident,item,prefix,part in [('baseline',base,'baseline-evaluation','baseline')]+[(x['phase'],x,'confirmation-and-Test',x['phase'])for x in terminal['phases']]:
 cases.append(dict(id=ident,native=roots[prefix]+'/'+part+'/native',primary_prefix=prefix+'/'+part+'/native',counts={k:item['counts'][k]for k in ['TP','FP','FN','TN']},threshold=100. if ident=='baseline'else item['effective_threshold'],model_revision=item['model_revision']))
q=dict(kind='timelearner_declared_closed_diagnostic24_primary',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204',actor_commit='485c2ee51047cc7fc4931d96ce7c1eb20835f9a1',data_root='/mnt/disk2tb/Nmsdk-StructTrainExpData',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',data_registry='/home/user/Nmsdk-experiments/closed-cadence-data2-volume-20261201.sqlite3',archive_registry='/home/user/Nmsdk-experiments/resource-reservations-archive-publication.sqlite3',roots=roots,source_jobs=v['control_jobs'],contained_groups=v['groups'],cases=cases,worker_sha256=hashlib.sha256(raw).hexdigest(),catalogue_relative_path='experiments/2026-12-05/'+job+'.json',original_Train_execution='timeout',original_Train_runtime_capture='incomplete_loaded_files',maximum_source_bytes=2*1024**3,new_Native_calls=0,new_Train=False)
(C/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
s='''from pathlib import Path
import sys,subprocess,json
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/matched-physical-485c2ee51047-20261204'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
groups=GROUPS;assert all(inspect(Path(x))['all_processes_closed']for x in groups)
assert subprocess.check_output(['systemctl','--user','show','tl-'+LAST+'.service','-p','MainPID'],text=True).strip()=='MainPID=0'
print(json.dumps({x:Reservations.open_existing(B/x).inspect()['available']for x in ['resource-reservations.sqlite3','closed-cadence-data2-volume-20261201.sqlite3','resource-reservations-archive-publication.sqlite3']}))
'''.replace('GROUPS',repr(v['groups'])).replace('LAST',repr(last))
pre=remote('final-Classic-diagnostic24-primary-preflight','12',s);(T/'tl-final-Classic-diagnostic24-primary-preflight-20261205.json').write_text(json.dumps(pre,indent=2),'utf8')
result=control_dispatch('12',q['base'],job,C,memory=2*1024**3,wall=7400)
(T/'tl-final-Classic-diagnostic24-primary-launch-20261205.json').write_text(json.dumps(dict(request=q,launch=result),indent=2),'utf8');print(json.dumps(dict(job=job,preflight=pre,launch=result)))
