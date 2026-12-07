from pathlib import Path
import os,sys,json,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,sys,subprocess,shutil,datetime,importlib.util
B=Path('/media/user/Data/TimeLearnerRefactor');D=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');sys.path.insert(0,str(B/'operators/generated-json-197819aee79e-20261201'));from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
spec=importlib.util.find_spec('matplotlib');out=dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),Data2_marker=json.loads((D/'data.root.json').read_bytes()),Data2_free_bytes=shutil.disk_usage(D).free,same_local_and_archive_device=B.stat().st_dev==Path('/media/user/Data/Nmsdk-StructTrainExpArchive').stat().st_dev,matplotlib_location=str(spec.origin)if spec else None,new_actor_exists=(B/'operators/report-cache-timing-4188fa7749db-20261201').exists(),volume_registries={},plotting_candidates=[str(p)for root in [Path('/home/user/.local/lib'),B]for pat in ['python*/site-packages/matplotlib','*/lib/python*/site-packages/matplotlib','*matplotlib*','*plot*']for p in root.glob(pat)])
for name in ['resource-reservations.sqlite3','resource-reservations-disk2tb.sqlite3']:
 p=B/name
 if p.is_file():
  v=Reservations.open_existing(p).inspect();out['volume_registries'][name]=dict(capacity=v['capacity'],reserved=v['reserved'],managed_units=Reservations.open_existing(p).managed_units)
js=['M40-ClassicRs-TauCquarter-frozen-after-observer-stop-20261201-r2','M40-ClassicRs-COn-24-independent-primary-reader-20261201-r5'];out['jobs']=[]
for j in js:
 S=B/'readbacks'/j;out['jobs'].append(dict(job=j,state=subprocess.check_output(['systemctl','--user','show','timelearner-'+j+'.service','-p','MainPID','-p','ActiveState'],text=True),files={n:json.loads((S/n).read_bytes())for n in ['terminal.json','failure.json']if(S/n).is_file()}))
print(json.dumps(out))
'''
r=remote('M40-cycle3-publication-readiness-20261201','17',s);p=T/'TimeLearner-report-cache-Python-4188fa7749db-20261201.pack';raw=p.read_bytes();assert len(raw)==5458203 and hashlib.sha256(raw).hexdigest()=='d80906f6734e26572f332bd54c5fe50e5afd46b8d7de041966169e85a17bf40b';print(json.dumps(dict(server=r,source_pack=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())),indent=2))
