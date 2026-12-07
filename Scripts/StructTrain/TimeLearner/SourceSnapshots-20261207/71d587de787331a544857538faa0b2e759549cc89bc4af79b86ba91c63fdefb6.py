from tl_data4_ops_20261206 import *
p=T/'tl_build_published_host_catalogue_20261206.py';s=p.read_text(encoding='utf-8-sig');old="loose=list({_source_path(r['record']['path']).as_posix():r for r in loose}.values())";new="loose=list({_source_path(r['record'] if isinstance(r['record'],str) else r['record']['path']).as_posix():r for r in loose}.values())";assert s.count(old)==1;p.write_text(s.replace(old,new),encoding='utf-8');compile(p.read_text(),str(p),'exec')
for h in (11,4):
 c='''from pathlib import Path
import sys,json
B=Path(CFG);A=B/ACTOR;O=B/'maintenance/Data4Consolidation-20261207-a1/remaining-support-files-a1';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
r={'closure':inspect(O/'contained'),'files':{p.name:p.stat().st_size for p in O.iterdir()if p.is_file()},'tail':{}}
for p in O.rglob('*'):
 if p.is_file()and p.name in('stdout.log','stderr.log'):r['tail'][str(p)]=p.read_text(errors='replace')[-1500:]
print(json.dumps(r))
'''.replace('CFG',repr(BASE[h])).replace('ACTOR',repr('operators/data4-storage-3e06363af0c7-20261206'if h==11 else'maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206'))
 print(h,json.dumps(remote(h,c),ensure_ascii=False))
