import json,sys
from pathlib import Path
sys.path.insert(0,r'C:\Projects\nmsdk-axone-sdks\0af2f8e0')
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
ctl=Path(r'C:\Projects\nmsdk-axone-control')
with OwnedWorker(python=sys.executable,entry=ctl/'Read-Server15MainP6FirstGroupFailure.py',arguments=['--output',str(ctl/'main-p6-first-group-inventory-223-02')],output=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\main-p6-first-group-inventory-223-02'),memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800)as worker:job=worker.wait()
assert job['execution']=='completed'and job['validity']=='valid'and job['returncode']==0 and job['all_processes_closed']and not job['descendants_terminated']
result=json.loads((ctl/'main-p6-first-group-inventory-223-02/result.json').read_bytes());assert result['complete']