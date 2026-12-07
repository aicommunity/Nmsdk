from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,shlex,subprocess,shutil
B=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/build');D=B/'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir';r={'directory':str(D),'files':{},'runtime':[],'disk_free':shutil.disk_usage(B).free}
for name in('link.txt','flags.make','build.make'):
 p=D/name
 if p.is_file():r['files'][name]=p.read_text()
for p in (B.parent/'runtime').iterdir():r['runtime'].append(dict(name=p.name,size=p.stat().st_size if p.is_file()else None,link=p.is_symlink(),directory=p.is_dir()))
print(json.dumps(r))
'''
r=remote('cold-comparison-link-template','17',s);(T/'tl-cold-comparison-link-template-20261204.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(dict(directory=r['directory'],file_names=list(r['files']),flags=r['files'].get('flags.make'),link=r['files'].get('link.txt','')[:500],runtime=r['runtime'][:14],disk_free=r['disk_free'])))
