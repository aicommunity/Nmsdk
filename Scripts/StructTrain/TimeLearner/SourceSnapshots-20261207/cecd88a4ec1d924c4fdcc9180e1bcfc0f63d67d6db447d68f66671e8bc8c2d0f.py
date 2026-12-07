from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sys,shutil
sys.dont_write_bytecode=True;A=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2/operators/inhibition-science-a95ea782c641-20261203');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks/M40-ClassicRs-COn-24-independent-primary-reader-20261201-r5';P=O/'packet/bundle.json';r=dict(target=str(O/'restored'),target_exists=(O/'restored').is_dir(),output_files=[p.name for p in O.iterdir()],source_bundle=file_record(P),bundle_head={k:v for k,v in json.loads(P.read_bytes()).items()if k!='members'},first_member=list(json.loads(P.read_bytes())['members'].items())[:1],pool=Reservations.read_snapshot(B/'resource-reservations.sqlite3'),disk_free=shutil.disk_usage(B).free)
print(json.dumps(r))
'''
r=remote('M40-single-cache-preflight','17',s);(T/'tl-M40-single-cache-preflight-20261203.json').write_text(json.dumps(r,indent=2),'utf8');r['pool']={k:v for k,v in r['pool'].items()if k not in('leases',)};print(json.dumps(r)[:5000])
