from tl_data4_ops_20261206 import *
O=BASE[12]+'/maintenance/Data4Consolidation-20261206-a1/catalogue-and-known-links-acceptance-a1'
W=r'''
from pathlib import Path
import os,sys,json,subprocess,threading,traceback,shutil
B=Path('/home/user/Nmsdk-experiments');A=B/'operators/data4-storage-ae918ee33d04-20261206';O=Path(OUTPUT);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import restore_source
from Scripts.StructTrain.TimeLearner import external_archive as archive
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
assert shutil.disk_usage(O).free>=40*1024**3
lease=reg.reserve('Jump12-Data4-catalogue-and-known-links-acceptance-20261206-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=8*1024**3))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);tmp=O/'tmp';tmp.mkdir();env={**os.environ,'TEMP':str(tmp),'TMPDIR':str(tmp),'PYTHONDONTWRITEBYTECODE':'1','NMSDK_STRUCTTRAIN_ARCHIVE_ROOT':str(AR),'NMSDK_STRUCTTRAIN_DATA_ROOT':'/nonexistent-data2-for-Data4-acceptance'}
 modules=['test_immutable_data_dedup','test_tree_primary_bundle','test_archive_receive','test_consolidation_catalogue','test_archive_batch_publication']
 q=subprocess.run([sys.executable,'-B','-m','unittest',*['Scripts.StructTrain.TimeLearner.tests.'+n for n in modules],'-v'],cwd=A,env=env,capture_output=True,timeout=900)
 (O/'tests.txt').write_bytes(q.stdout+q.stderr)
 assert q.returncode==0 and b'Ran 15 tests'in q.stderr and b'skipped'not in q.stderr,(q.stdout+q.stderr).decode(errors='replace')
 os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(AR);os.environ['NMSDK_STRUCTTRAIN_DATA_ROOT']='/nonexistent-data2-for-Data4-acceptance'
 catalogue=AR/'maintenance/2026-12-06/host-12-closed-result-pack-a1.json';data=json.loads(catalogue.read_bytes());results=[]
 for ident in ('case-151','case-1'):
  case=next(c for c in data['cases']if c['case']==ident);source=next(iter(case['original_source_roots'].values()))
  result=restore_source(catalogue,source,O/ident,archive_root=AR,case_id=ident,maximum_expanded_bytes=512*1024**2)
  root=Path(result['restored_path']);nested=[]
  for p in root.rglob('*.archive.json'):
   ref=json.loads(p.read_bytes())
   if isinstance(ref,dict)and ref.get('kind')==archive.REFERENCE_KIND:
    actual=archive.resolve(ref,AR,data_root='/nonexistent-data2-for-Data4-acceptance');nested.append(dict(path=str(p.relative_to(root)),sha256=ref['sha256'],bytes=ref['bytes'],verified_on_Data4=True))
  results.append(dict(case=ident,restoration=result,nested_archive_references=nested))
 write_json_record(O/'result.json',dict(tests_run=15,passed=15,skipped=0,errors=0,actual_cases=results,Data2_used=False,new_native_calculations=0,scientific_verdict=None),output_root=O)
 print(json.dumps(dict(completed=True,tests=15,cases=len(results))),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Actual Data4 catalogue restoration and portable link/FIFO/ownership acceptance completed or failure retained')
'''
code=W.replace('OUTPUT',repr(O));x=launch(12,BASE[12]+'/operators/data4-storage-ae918ee33d04-20261206',O,code,'Data4-portable-catalogue-actual-acceptance',memory=2*1024**3,wall=3600);save('tl-data4-portable-catalogue-actual-acceptance-launch-20261206.json',x);print(json.dumps(x))
