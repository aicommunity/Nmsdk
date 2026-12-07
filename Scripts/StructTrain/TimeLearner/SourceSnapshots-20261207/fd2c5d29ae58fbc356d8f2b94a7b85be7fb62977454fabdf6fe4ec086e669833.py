from tl_remote_api_20261130 import *
read=r'''from pathlib import Path
import json,sys
B=Path('/home/user/timelearner-refactor');C=B/'requests/Elder-quota-Classic-Rs-pair-actual-recognition-20261130-r4';q=json.loads((C/'request.json').read_bytes());O=B/'readbacks'/C.name;assert json.loads((O/'terminal.json').read_bytes())['execution']=='completed';D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner')/C.name;assert json.loads((D.parents[2]/'data.root.json').read_bytes())['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';conv=Path(q['conversion_result']);data=json.loads(conv.read_bytes());roots=[O,C,D,conv.parent,Path(q['sdk']),Path(q['actor'])];controls=[C]
for item in data['cases']:
 p=Path(item['recognition_DATA']['path']);roots.append(p.parent.parent);key=p.parent.parent.name
 for other in [B/'requests'/key,B/'readbacks'/(key+'-inputs')]:
  if other.is_dir():roots.append(other)
for name in q['cases']:
 key=C.name+'-'+name+'-threshold'
 for p in [B/'requests'/key,B/'readbacks'/key,B/'readbacks'/(key+'-inputs')]:
  if p.is_dir():roots.append(p)
roots=list(dict.fromkeys(roots));groups=sorted(set(str(x.parent)for root in roots for x in root.rglob('owned-unit.json')));controls.extend(p for p in roots if p.parent==B/'requests'and(p/'.git').exists()and p not in controls);print(json.dumps(dict(source_directories=[str(p)for p in roots],contained_groups=groups,control_roots=[str(p)for p in controls],closed_owner_files=[str(O/'owner.json')],terminal_files=[str(O/'terminal.json')],runtime=q['runtime'],sdk=q['sdk'],actor=q['actor'],actor_commit=q['actor_commit'])))
'''
scope=remote('Elder-Rs-pair-primary-archive-scope','11',read,timeout=55);old=T/'COn-Train-actual-Test-complete-primary-17-20261130-r2-controls';w=(old/'worker.py').read_text('utf8');ast.parse(w);j='Elder-ClassicRs-pair-actual-Test-primary-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_closed_saved_Classic_Rs_pair_actual_Test_primary',schema_version=1,job_id=j,unit='timelearner-'+j,base='/home/user/timelearner-refactor',floor=2*1024**3,archive='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',maximum_expanded_bytes=8*1024**3,catalogue_kind='timelearner_saved_Classic_Rs_pair_actual_Test_full_primary',catalogue_relative='experiments/2026-11-30/'+j+'.json',SDK_included=True,original_Train_primary_closure_not_claimed=True,**{k:v for k,v in scope.items()if k!='sdk'},worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('11',q['base'],j,D,memory=3*1024**3,wall=19000))
