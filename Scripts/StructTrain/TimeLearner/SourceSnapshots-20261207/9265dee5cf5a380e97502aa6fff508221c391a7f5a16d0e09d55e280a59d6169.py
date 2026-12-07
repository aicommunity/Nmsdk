from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,subprocess,datetime,shutil
B=Path('/home/user/Nmsdk-experiments');job='classic-ns-balanced-short16-worker4-20261202-r2';C=B/'requests'/job;O=B/'readbacks'/job;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.closed_split_output import verify_closed
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
assert file_record(C/'request.json')['sha256']=='ae85832482026c8d92f7eaea585ad2e9c8f322b52c3207acab32357b2e0bb56f'
w=dict(kind='closed_parallel_orders_split_output_v1',request=file_record(C/'request.json'),terminal=file_record(O/'terminal.json'),owner=file_record(O/'owner.json'),unit=q['unit'],invocation_id='7ba14ba028d545dda7172737cac9184b')
closure=verify_closed(B,w);terminal=json.loads((O/'terminal.json').read_bytes());assert terminal['completed_cases']==16 and terminal['observations']==128
children=[]
for root in [O,Path(closure['output'])]:
 for p in root.rglob('owned-unit.json'):
  observed=inspect(p.parent);assert observed['all_processes_closed']is True;children.append({'directory':str(p.parent),'binding':observed['binding'],'all_processes_closed':True})
regs={}
for p in B.glob('*.sqlite3'):
 try:
  pool=Reservations.open_existing(p);r=pool.inspect();regs[p.name]={'capacity':r['capacity'],'reserved':r['reserved'],'disk_only':pool.disk_only}
 except Exception as e:regs[p.name]={'read_error':repr(e)}
print(json.dumps({'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':str(O),'source_request':q,'source_request_record':file_record(C/'request.json'),'source_terminal':w['terminal'],'source_owner':w['owner'],'split_output':w,'parent_closure':closure,'child_closures':children,'terminal':terminal,'actor':str(A),'actor_commit':q['actor_commit'],'registries':regs,'free_root':shutil.disk_usage(B).free,'free_data2':shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free}))
'''
r=remote('ClassicNs-short16-closed-source-and-archive-admission-20261203','4',s,timeout=60);(T/'tl-ClassicNs-short16-closed-source-and-archive-admission-20261203.json').write_text(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps({'UTC':r['UTC'],'parent_closed':r['parent_closure']['parent_identity_live']is False,'child_groups_closed':len(r['child_closures']),'cases':r['terminal']['completed_cases'],'observations':r['terminal']['observations'],'registries':r['registries'],'case_counts':[{'case_id':c['case_id'],'counts':{k:c['counts'][k]for k in('TP','FP','FN','TN')}}for c in r['terminal']['cases']]}))
