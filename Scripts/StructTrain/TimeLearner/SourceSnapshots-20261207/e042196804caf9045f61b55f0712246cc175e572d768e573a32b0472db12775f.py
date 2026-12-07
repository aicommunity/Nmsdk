from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,hashlib
H=Path('/home/user/TimeLearnerSdkBuilds/classic-source-routing-20261204-r1')
p=H/'build/CMakeCache.txt'
r={'cache':str(p),'exists':p.is_file()}
if p.is_file():r['entries']=[l for l in p.read_text().splitlines() if any(k in l for k in ('GTEST','gtest','googletest','Qt5_DIR','Qt6_DIR','CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_CXX_COMPILER')) and not l.startswith('//')]
print(json.dumps(r))
'''
r=remote('final-component-cached-GTest-source-20261205','17',s)
(T/'tl-final-component-cached-GTest-source-20261205.json').write_text(json.dumps(r,indent=2),'utf8')
print('17',r)
s='''from pathlib import Path
import json,hashlib,sys
A=Path('/home/user/Nmsdk-experiments/operators/matched-physical-485c2ee51047-20261204');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
P=Path('/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/logs/NeuroModelerConsole-runtime.json')
v=json.loads(P.read_bytes());verify_runtime(v)
assert source_closure(Path('/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2/source'))==v['source_closure']
print(json.dumps(dict(record=file_record(P),actor_commit=__import__('subprocess').check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip(),executable=v['executable'],resources=v.get('resources'),verified=True)))
'''
r=remote('final-ClassicNsFast-new-import-runtime-20261205','12',s)
(T/'tl-final-ClassicNsFast-new-import-runtime-20261205.json').write_text(json.dumps(r,indent=2),'utf8')
print('12 runtime',r['verified'],r['record'])
