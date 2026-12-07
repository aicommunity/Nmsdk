from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,shutil
j='M40-offload-closed-ClassicRs-fr1110-cache-20261203-r1';B=Path('/media/user/Data/TimeLearnerRefactor');O=B/'readbacks'/j;dest=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/m40-offloaded-20261203/Classic-Rs-gallery-recovery-fr1110');r=dict(unit=subprocess.check_output(['systemctl','--user','show','tl-'+j,'-p','MainPID','-p','ActiveState'],text=True),metadata_files=[p.name for p in O.glob('*.json')],free_Data4=shutil.disk_usage(B).free)
if (O/'terminal.json').is_file():r['terminal']=json.loads((O/'terminal.json').read_bytes())
elif (O/'failure.json').is_file():r['failure']=json.loads((O/'failure.json').read_bytes())
elif (O/'owner.json').is_file():
 owner=json.loads((O/'owner.json').read_bytes());p=Path('/proc')/str(owner['pid']);assert p.exists()and p.joinpath('stat').read_text().rsplit(') ',1)[1].split()[19]==owner['start_ticks'];r['live_owned_pid']=owner['pid'];r['io']=p.joinpath('io').read_text();files=[x for x in dest.rglob('*')if x.is_file()]if dest.is_dir()else[];r['destination_files']=len(files);r['destination_bytes']=sum(x.stat().st_size for x in files)
print(json.dumps(r))
'''
r=remote('M40-cache-offload-live-progress','17',s)
(T/'tl-M40-cache-offload-live-progress-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
