"""Own the authority's metadata-only verification of the two peer readers."""
import json,os,socket,sys
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True;sys.path.insert(0,str(SDK))
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
out=CTL/'peer-shared231-authority-owner-01';assert not out.exists();out.mkdir()
with OwnedWorker(python=sys.executable,entry=CTL/'consolidate-peer-archive-readers-231.py',arguments=[],output=out/'worker',
    memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=900)as worker:job=worker.wait()
complete=job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
(out/'result.json').write_text(json.dumps(dict(kind='axone_peer_shared_reader_authority_owner',finished=True,complete=complete,models_executed=False,owned_job=job),indent=2)+'\n')
raise SystemExit(0 if complete else 1)
