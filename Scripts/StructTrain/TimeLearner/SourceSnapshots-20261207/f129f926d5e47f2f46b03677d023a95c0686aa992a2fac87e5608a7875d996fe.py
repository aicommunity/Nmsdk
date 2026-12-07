from pathlib import Path
import os,sys,json,concurrent.futures
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote
s12='''from pathlib import Path
import json
B=Path('/home/user/Nmsdk-experiments');jobs=['Jump12-final-Branch-Ns-AdditionalLT-cold-20261204-r1','Jump12-L8-DATA4-audit-import-prepare-20261203-r3']
r={}
for job in jobs:
 p=B/'requests'/job/'request.json'
 if p.is_file():r[job]=json.loads(p.read_bytes())
H=Path('/home/user/Nmsdk-builds/Jump12-H1-native-SDK-20261203-r2')
r['H1_top']=[p.name for p in H.iterdir()]
r['console_manifests']=[str(p) for p in H.glob('*/NeuroModelerConsole-runtime.json')]
print(json.dumps(r))
'''
s17='''from pathlib import Path
import json,shutil
H=Path('/home/user/TimeLearnerSdkBuilds/classic-source-routing-20261204-r1')
r={'top':[p.name for p in H.iterdir()],'gtest':[],'cmake':shutil.which('cmake'),'Qt5':Path('/usr/lib/x86_64-linux-gnu/cmake/Qt5/Qt5Config.cmake').is_file()}
for pat in ('*/_deps/googletest-src','*/*/_deps/googletest-src'):
 r['gtest'] += [str(p) for p in H.glob(pat) if (p/'CMakeLists.txt').is_file()]
P=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/experiments/timelearner/M40-final-Classic-Ns-Fast3-cold-20261204-r1/train/native/train_physical_model_data.json')
v=json.loads(P.read_bytes());r['capture_record']=v['capture_record'];r['controls']=v['controls'];r['initial_reference_count']=len(v['capture_record'].get('references',[]))
print(json.dumps(r))
'''
out={}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 fs={pool.submit(remote,'final-support-'+ip+'-20261205',ip,s,timeout=55):ip for ip,s in [('12',s12),('17',s17)]}
 for f,ip in fs.items():
  try:out[ip]=f.result()
  except Exception as e:out[ip]={'error':repr(e)}
(T/'tl-final-support-20261205.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
for ip,v in out.items():
 print(ip, {k:val for k,val in v.items() if k not in ('capture_record','controls') and not k.startswith('Jump12-')})
 if 'capture_record' in v: print('capture',{k:val for k,val in v['capture_record'].items() if k!='references'})
