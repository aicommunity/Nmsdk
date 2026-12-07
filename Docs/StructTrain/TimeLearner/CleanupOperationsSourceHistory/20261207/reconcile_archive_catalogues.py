# One-off controller; the owned runtime supplies CFG. Preserved for audit history.

from pathlib import Path
import sys,json,time,threading,traceback,hashlib,collections,shutil
B=Path(CFG['base']);A=Path(CFG['actor']);O=Path(CFG['output']);AR=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert shutil.disk_usage(B).free>32*1024**3+128*1024**2
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Final-Data4-catalogue-reconciliation-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=128*1024**2));stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start();seen={};metadata=set();missing=[];queue=[];case_count=0;named_checks=[]
def check(ref):
 ar.validate_reference(ref);key=(ref['schema_version'],ref['sha256'])
 if key in seen:return
 if ref['schema_version']==1:
  p=AR/ref['object'];assert not p.is_symlink()and p.is_file()and p.stat().st_size==ref['bytes'],str(p)
 else:
  p=ar.resolve(ref,AR,data_root=Path('/unavailable-Data2-final-reconciliation'));assert p.is_relative_to(AR)
 seen[key]=ref

def walk(value):
 if isinstance(value,dict):
  if value.get('kind')==ar.REFERENCE_KIND:check(value);return
  for k,v in value.items():
   if k=='package_files'and isinstance(v,dict):
    for name,ref in v.items():
     check(ref)
     if name.endswith('.json'):queue.append(ref)
   elif k=='source_records'and isinstance(v,dict):
    for ref in v.values():
     if isinstance(ref,dict)and ref.get('kind')==ar.REFERENCE_KIND:queue.append(ref)
   walk(v)
 elif isinstance(value,list):
  for v in value:walk(v)
try:
 walk(CFG['prior']);walk(CFG['extras'])
 for k in ['data_result_acceptance','additional_replay_runtimes','explicit_support_files']:queue.append(CFG['prior'][k])
 hosts=CFG['prior']['archived_result_statistics']['hosts'];assert sum(h['nonempty_trees']for h in hosts)==5623
 for h in hosts:
  short=h['catalogue_ref'];ref=dict(kind=ar.REFERENCE_KIND,schema_version=1,archive_root=ar.DEFAULT_ROOT,object='objects/sha256/'+short['sha256'][:2]+'/'+short['sha256'],**short);raw=ar.resolve(ref,AR).read_bytes();named=AR/h['catalogue_relative'];assert named.stat().st_size==short['bytes']and hashlib.sha256(named.read_bytes()).hexdigest()==short['sha256'];cat=json.loads(raw);assert len(cat['cases'])==h['nonempty_trees'];case_count+=len(cat['cases']);walk(cat);metadata.add(ref['sha256']);named_checks.append(dict(host=h['host'],cases=len(cat['cases']),named_sha256=short['sha256']))
 for name in ['local-metrics-report-cache-a1.json','working-documents-a1.json']:
  p=AR/'maintenance/2026-12-06'/name
  if p.is_file():walk(json.loads(p.read_bytes()))
 i=0
 while queue:
  ref=queue.pop()
  if ref['sha256']in metadata:continue
  check(ref);assert ref['bytes']<128*1024**2,'metadata object budget';value=json.loads(ar.resolve(ref,AR).read_bytes());metadata.add(ref['sha256']);walk(value);i+=1
  if i%500==0:
   q=O/'progress.pending';q.write_text(json.dumps(dict(metadata_objects=len(metadata),references=len(seen),queued=len(queue))));q.replace(O/'progress.json')
 write_json_record(O/'result.json',dict(kind='TimeLearner_Data4_final_catalogue_reconciliation',schema_version=1,host_cases=case_count,named_catalogues=named_checks,metadata_objects_full_SHA_verified=len(metadata),references_present_and_size_verified=len(seen),references_missing=0,primary_payload_full_SHA_and_stream_checks='retained prior immutable publication/restoration proofs; not all payloads reread in this pass',legacy_Data2_references_resolved_on_Data4=sum(k[0]==2 for k in seen),new_native_calls=0,source_files_modified=False),output_root=O)
except BaseException as e:write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_modified=False),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Final catalogue closure reconciliation closed')
