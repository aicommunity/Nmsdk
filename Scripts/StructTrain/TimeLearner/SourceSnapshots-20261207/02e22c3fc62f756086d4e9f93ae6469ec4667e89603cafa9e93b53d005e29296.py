from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import subprocess,json
B=Path('/home/user/timelearner-refactor');r={}
for name in ['source-order-fixed-a1','closure-s06-native-service','closure-s07-native-edits','source-stopped-normal-a1','readbacks/classic-count8-all-order-elder-fr577']:
 p=B/name;z=subprocess.run(['du','-x','-B1','--max-depth=2',str(p)],capture_output=True,text=True,timeout=15);lines=[]
 for l in z.stdout.splitlines():n,f=l.split('\t',1);lines.append((int(n),f))
 r[name]=sorted(lines,reverse=True)[:10]
print(json.dumps(r))
'''
print(json.dumps(remote('elder-heavy-dir-kinds','11',s))[:6000])
