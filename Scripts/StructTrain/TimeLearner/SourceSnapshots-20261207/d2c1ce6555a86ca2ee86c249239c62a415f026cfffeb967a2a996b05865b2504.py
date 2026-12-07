from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
p=Path('/proc/2589442');B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks/Jump12-parallel-orders-preflight-20261201'
fields=p.joinpath('stat').read_text().rsplit(') ',1)[1].split()if p.exists()else None
status={l.split(':',1)[0]:l.split(':',1)[1].strip()for l in(p/'status').read_text().splitlines()if l.split(':',1)[0]in ['Name','State','VmHWM','VmRSS','Threads']}if p.exists()else None
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),pid_exists=p.exists(),stat_fields={k:fields[i]for k,i in [('state',0),('utime',11),('stime',12),('start_ticks',19)]}if fields else None,status=status,wchan=(p/'wchan').read_text()if p.exists()else None,output_files=[str(x.relative_to(O))for x in O.rglob('*')if x.is_file()])))
'''
print(json.dumps(remote('Jump12-preflight-live-profile-20261201','12',s,timeout=60),ensure_ascii=False))
