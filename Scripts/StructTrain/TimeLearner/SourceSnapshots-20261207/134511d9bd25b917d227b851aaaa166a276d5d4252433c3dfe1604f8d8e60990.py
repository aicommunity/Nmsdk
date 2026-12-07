from pathlib import Path
import sys,os,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import sys,json,shutil,hashlib,ctypes
B=Path('D:/Projects/TimeLearnerWorker');A=B/'source-report-cache-timing-4188fa7749db-20261201';sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();m=api.Memory();m.length=ctypes.sizeof(m);api.check(api.memory_status(ctypes.byref(m)))
archive=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');data=Path('//10.245.1.15/E/Nmsdk-StructTrainExpData')
r={'archive_marker':file_record(archive/'archive.root.json'),'data2_marker':file_record(data/'data.root.json'),'archive_free':shutil.disk_usage(archive).free,'data2_free':shutil.disk_usage(data).free,'local_free':shutil.disk_usage(B).free,'RAM_available':int(m.available_physical),'RAM_total':int(m.total_physical),'actor_archive_policy':file_record(Path(ar.__file__)),'has_store_data2':hasattr(ar,'store_data2'),'has_resolve':hasattr(ar,'resolve'),'ongoing_main_live':live(api,k,{'pid':14600,'executable':'C:/Python313/pythonw.exe','creation_filetime':'134407236722087974'})}
assert json.loads((data/'data.root.json').read_bytes())['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3'
print(json.dumps(r))
'''
r=remote('core12-Windows-archive-resource-marker-preflight-20261203','8',s,py='C:/Python313/python.exe -X utf8',timeout=50)
(T/'tl-core12-Windows-archive-resource-marker-preflight-20261203.json').write_text(json.dumps(r,indent=2)+'\n','utf8')
print(json.dumps(r))
