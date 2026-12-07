from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import sys,json,hashlib
B=Path('/home/user/Nmsdk-experiments');sys.path.insert(0,str(B/'operators/publication-LT-67050207245b-20261201'))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.runtime import file_record
v=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect();paths=['/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Declared-envelope-source-packets-fr1561/source-declaration.json','/home/user/Nmsdk-build-tools/cmake-3.28.4/cmake/data/bin/cmake','/home/user/Nmsdk-builds/native-recorded-inputs-fr743/build/cmake/nmsdk-make.sh','/home/user/Nmsdk-builds/native-image-rest-diagnostic-fr220/build/_deps/googletest-src/CMakeLists.txt','/usr/bin/c++','/usr/bin/cc','/usr/bin/gmake']
records=[file_record(Path(p))for p in paths]
old=json.loads(Path(paths[0]).read_bytes());print(json.dumps(dict(capacity=v['capacity'],reserved=v['reserved'],available=v.get('available'),held_jobs=[l['job_id']for l in v['leases']if l['state']=='held'],records=records,dependency_commits=[dict(relative=r['relative'],commit=r['projection']['commit'])for r in old['variants']['candidate']])))
'''
r=remote('physical-snapshot-worker4-admission','4',s,timeout=45);(T/'tl-physical-snapshot-worker4-admission-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
