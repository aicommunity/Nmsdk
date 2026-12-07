from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
proof=json.loads((T/'tl-core12-primary-archive-current-20261203.json').read_bytes())['terminal']
s=r'''
from pathlib import Path
import sys,json,hashlib
A=Path('/media/user/Data/TimeLearnerRefactor/operators/split-output-archive-55405cc0632a-20261202-r2');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.external_archive import resolve
p=PAYLOAD;root=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');records={}
for key,ref in {'catalogue':p['catalogue_object'],**p['objects']}.items():
 path=resolve(ref,root,data_root=data);records[key]={'path':str(path),'sha256':ref['sha256'],'size':path.stat().st_size}
cat=json.loads(Path(records['catalogue']['path']).read_bytes());bundle=json.loads(Path(records['bundle.json']['path']).read_bytes());named=root/'experiments/2026-12-03/Win8-Core12-recognition-full-primary-20261203.json'
assert named.read_bytes()==Path(records['catalogue']['path']).read_bytes();assert len(bundle['members'])==cat['members']==p['members']==3380
assert sum(r['bytes']for r in bundle['members'].values())==cat['expanded_bytes']==p['expanded_bytes']
assert len(cat['source_cases'])==12 and sum(len(r['phases'])for r in cat['source_cases'])==24
assert cat['bound_closed_identity_records']==142
print(json.dumps({'objects_verified':records,'catalogue':cat,'member_count':len(bundle['members']),'expanded_bytes':cat['expanded_bytes'],'named_catalogue_equal':True,'new_Native_calls':0}))
'''.replace('PAYLOAD',repr(proof))
r=remote('core12-primary-M40-published-closure-20261203','17',s,timeout=55);(T/'tl-core12-primary-M40-published-closure-20261203.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps({'objects':r['objects_verified'],'members':r['member_count'],'expanded':r['expanded_bytes'],'named_catalogue_equal':r['named_catalogue_equal']}))
