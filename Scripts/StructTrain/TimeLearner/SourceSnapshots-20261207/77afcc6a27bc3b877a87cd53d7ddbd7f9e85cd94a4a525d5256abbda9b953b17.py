from pathlib import Path
import sys,os,json,base64,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,base64,hashlib
R=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-graph20-response32-gate-20261203-r1/accepted-gate.json');gate=json.loads(R.read_bytes());r={}
for case in ('Branch-Rs-Gen-segment_ei','Branch-Rs-Gen-next_segment'):
 rec=gate['effects'][case]['traces']['enabled0'];p=Path(rec['path']);raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==rec['sha256'];r[case]=dict(record=rec,base64=base64.b64encode(raw).decode())
print(json.dumps(r))
'''
r=remote('next-Windows-cases-exact-Linux-CSV','12',s);O=T/'tl-next-Windows-exact-Linux-CSV-20261203';O.mkdir()
for case,row in r.items():raw=base64.b64decode(row.pop('base64'),validate=True);assert hashlib.sha256(raw).hexdigest()==row['record']['sha256'];(O/(case+'.csv')).write_bytes(raw)
(O/'records.json').write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r))
