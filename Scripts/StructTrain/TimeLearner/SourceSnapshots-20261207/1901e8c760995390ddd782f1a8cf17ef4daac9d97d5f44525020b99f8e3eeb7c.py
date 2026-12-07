from pathlib import Path
import os,sys,json,concurrent.futures,ast
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
new='f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8';old='adf4fa7a9f14d59b1a223b45dab825690ece449f'
files={}
for ip in ('11','17','12','4'):
 src=(T/('tl-463-primary-branch-sync-'+ip+'-20261205.py')).read_text('utf8')
 a=src.index('repos=');b=src.index(';floor=',a)
 roots=['/home/user/Nmsdk','/home/user/tl-agent/Nmsdk'] if ip=='11' else ['/home/user/tl-agent/Nmsdk'] if ip=='17' else ['/home/user/Nmsdk']
 src=src[:a]+'repos='+repr([dict(path=w,role='root',expected=new) for w in roots])+src[b:]
 ast.parse(src);files[ip]=src
with concurrent.futures.ThreadPoolExecutor(4) as ex:
 fs={ex.submit(remote,'f95a-Root-primary-refs-'+ip,ip,src,timeout=60):ip for ip,src in files.items()}
 out={}
 for f,ip in fs.items():
  try:out[ip]=f.result()
  except BaseException as e:out[ip]=dict(error=repr(e))
(T/'tl-f95a-linux-primary-refs-20261205.json').write_text(json.dumps(out,indent=2),'utf8')
for ip,r in out.items():print(ip,json.dumps(r)[:4200])
