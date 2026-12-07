from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/home/user/Nmsdk-experiments');J='Jump12-BranchRs-cadence32-Data2-full-primary-20261201';C=B/'requests'/J;O=B/'readbacks'/J;cache=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/archive-preparation')/J;files={}
for p in [C/'startup-or-operation-failure.json',O/'failure.json',O/'terminal.json']:
 if p.is_file():files[p.name]=json.loads(p.read_bytes())
state=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True).splitlines());pid=state['MainPID'];kernel=None
if pid!='0':
 p=Path('/proc',pid)
 if p.is_dir():kernel={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','State','VmRSS','VmHWM']}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=state,kernel=kernel,files=files,collection_manifest_exists=(O/'collection-manifest.json').is_file(),cache_files=[dict(name=p.name,size=p.stat().st_size)for p in cache.glob('*')if p.is_file()])))
'''
print(json.dumps(remote('Jump12-Branch32-Data2-archive-current-20261201','12',s,timeout=60),ensure_ascii=False))
