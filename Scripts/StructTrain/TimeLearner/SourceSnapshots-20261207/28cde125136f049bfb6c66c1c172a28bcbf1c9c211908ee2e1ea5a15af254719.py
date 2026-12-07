import sys,os,ast,concurrent.futures,collections
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
def one(h):
 c='''from pathlib import Path
import json,shutil,os,subprocess
B=Path(CFG);r={'host':HOST,'base_exists':B.is_dir(),'free_bytes':shutil.disk_usage(B).free if B.is_dir()else None}
r['children']=[dict(name=p.name,is_dir=p.is_dir(),link=p.is_symlink())for p in B.iterdir()]if B.is_dir()else[]
if os.name!='nt':r['native_processes']=subprocess.run(['ps','-eo','pid,args'],capture_output=True,text=True).stdout.splitlines()
print(json.dumps(r))
'''.replace('CFG',repr(BASE[h])).replace('HOST',str(h))
 try:
  x=remote(h,c,timeout=60);save('tl-postmigration-host-'+str(h)+'-preflight-20261207.json',x);return dict(host=h,reachable=True,children=len(x['children']),free_GiB=round(x['free_bytes']/1024**3,1),native=[r for r in x.get('native_processes',[])if'NeuroModelerConsole'in r and'python'not in r][:8])
 except Exception as e:return dict(host=h,error=str(e)[-700:])
with concurrent.futures.ThreadPoolExecutor(6)as p:
 for x in p.map(one,[11,17,12,4,8,14]):print(json.dumps(x,ensure_ascii=False),flush=True)
files=[p for p in T.iterdir()if p.is_file()and p.name.startswith(('tl_','tl-','nmsdk_'))and p.suffix.lower()in('.py','.ps1','.sh','.cmd','.bat')];print('LOCAL_HELPERS',len(files),'bytes',sum(p.stat().st_size for p in files))
