"""Read exact new SDK preparation; compilation/model acceptance is separate."""
import hashlib,json,socket
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');assert socket.gethostname().upper()=='AQUA3060'
p=ctl/'retained-main-build227-owner-01/result.json';o=json.loads(p.read_bytes());j=o['prepare_owned_job']
assert j['execution']=='completed'and j['validity']=='valid'and j['returncode']==0 and j['all_processes_closed']and not j['descendants_terminated']
cpath=p.parent/'build-controller/result.json';c=json.loads(cpath.read_bytes());s=c['source_before']
assert s['root']['head']=='63e99adf89d52de7105113ad8878ad35d3f44142'and all(v['status']==''for v in s.values())
def record(p):
 raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
v=dict(kind='axone_retained_main_exact_sdk_preparation_acceptance',complete=True,source_closure=s,
 models_executed=False,full_sdk_compiled=False,cpp51_executed=False,scope='Actual fresh frozen SDK and naturally closed preparation job; full build remains live',
 preparation_job=j,evidence=[record(p),record(cpath)])
t=ctl/'retained-main227-sdk-acceptance-01.json';assert not t.exists();t.write_text(json.dumps(v,indent=2)+'\n');print('exact_retained_sdk_prepared_no_native_attestation')
