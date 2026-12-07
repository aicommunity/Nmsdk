from tl_data4_ops_20261206 import *
c='''from pathlib import Path
import json
AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');d=json.loads((AR/'maintenance/2026-12-06/host-14-closed-result-pack-a2.json').read_bytes())
print(json.dumps(dict(deferred=d['empty_or_deferred_roots'],loose=d['pending_loose_entries'])))
''';x=remote(17,c);save('tl-data4-host14-deferred-and-loose-20261207.json',x);print(json.dumps(x,ensure_ascii=False))
for h in(11,17):
 c='''from pathlib import Path
import json
B=Path(CFG);dirs=[p for p in B.iterdir()if p.is_dir()and not p.is_symlink()and p.name.startswith(('runtime','pkg-'))and not any(x in p.name.lower()for x in('axone','arbor'))]
r=[]
for p in dirs:
 files=list(p.iterdir());r.append(dict(path=str(p),children=[q.name for q in files[:25]],kind='runtime'if p.name.startswith('runtime')else'pkg'))
print(json.dumps(dict(count=len(r),sample=r[:6],names=[x['path']for x in r])))
'''.replace('CFG',repr(BASE[h]));x=remote(h,c,timeout=60);save('tl-data4-runtime-scope-'+str(h)+'-20261207.json',x);print(h,json.dumps(dict(count=x['count'],sample=x['sample']),ensure_ascii=False))
