from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
q=json.loads((T/'M40-inhibition-Branch-Ns-Gen-off-20261203-r1-controls/request.json').read_bytes());print(json.dumps({k:q[k]for k in('runtime_manifest','sdk_source','actor')},indent=2))
s=r'''from pathlib import Path
import json,os,subprocess
q=CONFIG;R=Path(q['runtime_manifest']['path']);v=json.loads(R.read_bytes());root=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2');out={'runtime':v,'top_level':[str(p)for p in root.iterdir()],'caches':[],'links':[]}
for folder,dirs,files in os.walk(root):
 depth=len(Path(folder).relative_to(root).parts)
 if depth>4:dirs[:]=[];continue
 dirs[:]=[n for n in dirs if n not in('.git','RTlibs','ClDesc','operators','requests','readbacks','_deps')]
 if 'CMakeCache.txt'in files:out['caches'].append(str(Path(folder)/'CMakeCache.txt'))
 if 'link.txt'in files and 'Test_PulseLib_StorageComponents' in folder:out['links'].append(str(Path(folder)/'link.txt'))
print(json.dumps(out))
'''
r=remote('cold-comparison-prebuilt-compile-inventory','17','CONFIG='+repr(q)+'\n'+s);(T/'tl-cold-comparison-prebuilt-compile-inventory-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(top_level=r['top_level'],caches=r['caches'],links=r['links'],runtime_keys=list(r['runtime']),executable=r['runtime'].get('executable'))))
