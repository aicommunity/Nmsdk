from pathlib import Path
import sys,os,json,concurrent.futures
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
calls=[('17',r'''from pathlib import Path
import json,hashlib,shutil
out={}
for key,p in [('archive_marker',Path('/media/user/Data/Nmsdk-StructTrainExpArchive/archive.root.json')),('data2_marker',Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/data.root.json'))]:
 b=p.read_bytes();out[key]={'size':len(b),'sha256':hashlib.sha256(b).hexdigest()};out[key+'_free']=shutil.disk_usage(p.parent).free
print(json.dumps(out))
''','python3'),('8',r'''from pathlib import Path
import sys,json,ctypes
A=Path('D:/Projects/TimeLearnerWorker/source-report-cache-timing-4188fa7749db-20261201');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();m=api.Memory();m.length=ctypes.sizeof(m);api.check(api.memory_status(ctypes.byref(m)))
print(json.dumps({'archive_policy':file_record(Path(ar.__file__)),'has_store_data2':hasattr(ar,'store_data2'),'RAM_total':int(m.total_physical),'RAM_available':int(m.available_physical),'ongoing_main_live':live(api,k,{'pid':14600,'executable':'C:/Python313/pythonw.exe','creation_filetime':'134407236722087974'})}))
''','C:/Python313/python.exe -X utf8')]
def call(v):
 ip,s,py=v;r=remote('core12-source-policy-marker-'+ip+'-20261203',ip,s,py=py,timeout=50);(T/('tl-core12-source-policy-marker-'+ip+'-20261203.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');return ip,r
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for r in ex.map(call,calls):print(json.dumps(r))
