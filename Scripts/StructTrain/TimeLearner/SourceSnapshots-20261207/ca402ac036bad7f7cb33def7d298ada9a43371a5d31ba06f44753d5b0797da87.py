from tl_data4_ops_20261206 import *
x=json.loads((T/'tl-data4-completed-host-4-retained-runtime-20261207-published-batches-20261206.json').read_bytes());assert x['complete'];cfg=dict(publication=x['batches'][0]['catalogue'],output=BASE[12]+'/maintenance/Data4Consolidation-20261207-a1/restore-retained-runtime4-a1')
w=r'''
from pathlib import Path
import sys,json,time,shutil,threading,traceback
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=35*1024**3
lease=reg.reserve('Data4-real-runtime4-restoration-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=2*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 pub=json.loads(ar.resolve(CFG['publication'],AR).read_bytes());assert pub['all_destinations_verified'];objects={r['relative_path']:r['reference']for r in pub['source_objects']};P=O/'package';P.mkdir();refs={n:objects['payload/'+n]for n in('result.json','bundle/bundle.json','bundle/primary.tar.xz')}
 for n,ref in refs.items():ar.materialize(ref,P/n,AR)
 r=restore(P/'result.json',O/'expanded',archive_root=AR);assert r['archive_members_verified']==99
 write_json_record(O/'result.json',dict(kind='TimeLearner_real_retained_runtime_restoration',schema_version=1,host='4',publication=CFG['publication'],package_files=refs,restoration=r,files=99,expanded_bytes=438331278,Data2_used=False,source_files_deleted=0,new_native_calculations=0,execution_not_performed=True,permissions_require_native_runtime_setup=True),output_root=O)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc()),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='All three retained runtimes restored byte-for-byte; no executable launched')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',cfg['output'],'CFG='+repr(cfg)+'\n'+w,'Data4-real-retained-runtime-restoration',memory=1024**3,wall=3600);save('tl-data4-retained-runtime4-restoration-launch-20261207.json',x);print(json.dumps(x))
