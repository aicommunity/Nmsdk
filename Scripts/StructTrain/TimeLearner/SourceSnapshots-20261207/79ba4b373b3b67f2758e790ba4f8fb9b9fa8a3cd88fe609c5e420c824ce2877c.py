from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,datetime,collections
B=Path(BASE);rows=[]
def stamp(p):
 st=p.stat();return dict(path=str(p.relative_to(B)),bytes=st.st_size,modified_UTC=datetime.datetime.fromtimestamp(st.st_mtime,datetime.timezone.utc).isoformat())
for path in PATHS:
 S=B/path;N=S/'native';r=dict(source_directory=str(S),primary_files=[]);files=[p for p in N.rglob('*')if p.is_file()and not p.is_symlink()];r['files']=len(files)
 for name in ['execution.json','train_stopped_state.json','train_stopped_summary.json','initial-state.json','model-after.json']:
  p=N/name
  if p.is_file():r['primary_files'].append(stamp(p))
 raw=[p for p in files if p.suffix=='.csv'or(p.suffix=='.json'and any(k in p.name for k in ['probe','trial','packet']))];r['last_packet_or_CSV_files']=[stamp(p)for p in sorted(raw,key=lambda p:p.stat().st_mtime)[-4:]]
 for name in ['process-result.json','process/result.json','process/capture-ready.json','process/capture-ack.json']:
  p=S/name
  if p.is_file():
   rec=stamp(p)
   if name.endswith('result.json'):
    v=json.loads(p.read_bytes());rec.update(execution=v.get('execution'),wall_seconds=v.get('wall_seconds'),reason=v.get('reason'))
   r['primary_files'].append(rec)
 rows.append(r)
print(json.dumps(dict(observed_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),timestamps_are_filesystem_metadata_not_native_phase_timers=True,sources=rows)))
'''
tasks=[('Jump12','12','/home/user/Nmsdk-experiments',['readbacks/Jump12-BranchRs-TauH0-Cquarter-candidate24-cold-20261201/train']),('M40','17','/media/user/Data/TimeLearnerRefactor',['readbacks/M40-ClassicRs-AsymRm-C1nF-Cquarter-cold-pair-20261201/tau_h0_cquarter/train','readbacks/M40-ClassicRs-AsymRm-Cpair-stopped-model-recognition-20261201-r2/tau_h0_cquarter/confirmation']),('Worker4','4','/home/user/Nmsdk-experiments',['readbacks/Worker4-ClassicNs-AsymRm-C1nF-Cquarter-cold-pair-20261201/tau_h0_cquarter/train'])]
with concurrent.futures.ThreadPoolExecutor(3)as pool:
 for n,f in [(n,pool.submit(remote,n+'-closed-training-chronology-cycle3-20261201',ip,s.replace('BASE',repr(b)).replace('PATHS',repr(paths)),timeout=90))for n,ip,b,paths in tasks]:
  try:print(json.dumps(dict(worker=n,result=f.result())))
  except Exception as e:print(json.dumps(dict(worker=n,error=repr(e))))
