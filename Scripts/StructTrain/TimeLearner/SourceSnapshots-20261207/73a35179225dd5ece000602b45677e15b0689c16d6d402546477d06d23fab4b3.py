from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,hashlib,datetime
A=Path('/home/user/Nmsdk-experiments/operators/frozen-cadence-91d2b4f25720-20261201');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
old=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Declared-envelope-source-packets-fr1561');f=old/'source-declaration.json';d=json.loads(f.read_bytes());rows=d['variants']['candidate']
pulse=next(r for r in rows if r['relative']=='Libraries/Nmsdk-PulseLib')['projection']
source=Path('/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130')
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),old_packet_root=str(old),old_declaration=file_record(f),pulse_projection=pulse,
 existing_sdk_source=str(source),existing_sdk_unchanged_files=[file_record(source/p)for p in ['Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Libraries/TrainingAlgorithms.cmake']],
 data_marker=file_record(old.parents[2]/'data.root.json'),new_Native_calls=0)))
'''
v=remote('observer-pair-packet-inputs-20261202','12',s,timeout=60)
(T/'tl-observer-pair-packet-inputs-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(dict(pulse_commit=v['pulse_projection']['commit'],prefixes=len(v['pulse_projection']['prefixes']),selected=v['pulse_projection']['selected_files'],old_declaration=v['old_declaration']),ensure_ascii=False))
