from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1/restore-host8-and-M40-catalogues-a1'
w=r'''
from pathlib import Path
import sys,json,os,subprocess,threading,traceback,shutil
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(OUTPUT);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import restore_source
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=36*1024**3
lease=reg.reserve('Jump12-Data4-restoration-Windows8-M40-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=2*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);tmp=O/'tmp';tmp.mkdir();env={**os.environ,'TEMP':str(tmp),'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1','NMSDK_STRUCTTRAIN_ARCHIVE_ROOT':str(AR),'NMSDK_STRUCTTRAIN_DATA_ROOT':'/nonexistent-data2-for-Data4-acceptance'}
 q=subprocess.run([sys.executable,'-B','-m','unittest','Scripts.StructTrain.TimeLearner.tests.test_tree_primary_bundle','-v'],cwd=A,env=env,capture_output=True,timeout=600);(O/'tests.txt').write_bytes(q.stdout+q.stderr);assert q.returncode==0 and b'Ran 4 tests'in q.stderr and b'skipped'not in q.stderr
 results=[]
 for h in('8','17'):
  catalogue=AR/'maintenance/2026-12-06'/('host-'+h+'-closed-result-pack-a1.json');data=json.loads(catalogue.read_bytes())
  candidates=[c for c in data['cases']if 0<c['expanded_bytes']<128*1024**2 and c['files']>=10 and any('native'in p.lower()for p in c['original_source_roots'].values())]
  assert candidates,('no_real_native_case',h)
  case=max(candidates,key=lambda c:c['expanded_bytes']);source=next(iter(case['original_source_roots'].values()))
  r=restore_source(catalogue,source,O/('host-'+h),archive_root=AR,case_id=case['case'],maximum_expanded_bytes=256*1024**2)
  results.append(dict(host=h,original=source,restoration=r))
 write_json_record(O/'result.json',dict(tests=4,passed=4,skipped=0,actual_cases=results,new_native_calculations=0,Data2_used=False,scientific_verdict=None),output_root=O);print(json.dumps(dict(completed=True,tests=4,actual_cases=len(results))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Restored Windows8 and M40 real native data from Data4 without Data2')
'''
x=launch(12,BASE[12]+'/operators/data4-storage-9e89d045c98a-20261206',O,w.replace('OUTPUT',repr(O)),'Data4-host8-M40-actual-restoration',memory=1024**3,wall=3600);save('tl-data4-restore-host8-M40-launch-20261206.json',x);print(json.dumps(x))
