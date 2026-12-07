from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,datetime
B=Path('/media/user/Data/TimeLearnerRefactor');J='M40-Branch32-catalogue-exact-byte-index-20261201-r2';O=B/'readbacks'/J;files={}
for p in [O/'terminal.json',O/'failure.json']:
 if p.is_file():files[p.name]=json.loads(p.read_bytes())
bundle=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/archive-preparation/Jump12-BranchRs-cadence32-Data2-full-primary-20261201/bundle.json');meta=json.loads(bundle.read_bytes())
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),state=subprocess.check_output(['systemctl','--user','show','timelearner-'+J+'.service','-p','MainPID','-p','ActiveState','-p','Result'],text=True),files=files,bundle_summary={k:meta.get(k)for k in ['schema_version','expanded_bytes','unique_content_bytes','archive_bytes','archive_sha256']})))
'''
print(json.dumps(remote('M40-Branch32-named-index-proof-r2-20261201','17',s,timeout=60),ensure_ascii=False))
