from tl_data4_ops_20261206 import *
W=r'''
from pathlib import Path
import sys,os,json,time,threading,traceback,shutil,zipfile,xml.etree.ElementTree as ET
cfg=CONFIG;B=Path(cfg['base']);A=B/'operators/data4-storage-c87b40a877f0-20261206';O=Path(cfg['output']);AR=Path(cfg['archive_root'])
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as archive
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
assert shutil.disk_usage(O).free>=cfg['floor']+cfg['budget']
lease=reg.reserve(cfg['job_id'],[dict(path=str(O),access='write'),dict(path=str(A),access='read'),dict(path=str(AR),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=cfg['budget']))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);started=time.time();P=O/'package';P.mkdir()
 for name,ref in cfg['files'].items():archive.materialize(ref,P/name,AR)
 index=json.loads((P/'bundle/bundle.json').read_bytes())
 assert sum(r['bytes']for r in index['members'].values())==cfg['expanded_bytes']
 result=restore(P/'result.json',O/'expanded')
 words=[];xmls=[]
 for name,row in index['members'].items():
  p=O/'expanded'/name
  if name.lower().endswith('.docx'):
   assert archive._sha(p)==row['sha256']
   with zipfile.ZipFile(p)as z:
    assert z.testzip()is None
    for member in ('word/document.xml','word/comments.xml'):
     if member in z.namelist():ET.fromstring(z.read(member))
   words.append(name)
  if name.endswith('/Model.xml'):
   tree=ET.parse(p);xmls.append(dict(path=name,root_tag=tree.getroot().tag))
 assert len(words)==cfg['expected_word_documents']
 write_json_record(O/'acceptance.json',dict(kind='Data4_actual_archive_full_restore',schema_version=1,archive_package=cfg['files'],restoration=result,expanded_bytes=cfg['expanded_bytes'],all_member_digests_verified=True,word_documents_checked=len(words),word_zip_and_xml_valid=True,native_model_xml=xmls,source_files_deleted=0,elapsed_seconds=time.time()-started),output_root=O)
 for p in (O/'expanded',P):
  assert p.resolve(strict=True).parent==O.resolve(strict=True) and not p.is_symlink()
  shutil.rmtree(p)
 write_json_record(O/'cache-retirement.json',dict(only_owned_restoration_cache_removed=True,original_sources_untouched=True,expanded_bytes=cfg['expanded_bytes']),output_root=O)
 print(json.dumps(dict(completed=True,expanded_bytes=cfg['expanded_bytes'],words=len(words),cache_removed=True)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Full central archive restoration completed or failure retained; original sources untouched')
'''
docs=json.loads((T/'tl-documents-named-catalogue-20261206.json').read_bytes())
large=json.loads((T/'tl-Data4-batch-83db6c60-c035-4108-bcc7-ec6b92b86440-result.json').read_bytes())['result']
configs=[dict(host=12,role='all-working-documents',files=docs['package_files'],expanded_bytes=docs['source_bytes'],expected_word_documents=167,budget=6*1024**3,floor=32*1024**3),dict(host=17,role='legacy-full-24GB-case',files={r['relative_path']:r['reference']for r in large['source_objects']},expanded_bytes=23890333651,expected_word_documents=0,budget=26*1024**3,floor=8*1024**3)]
for cfg in configs:
 h=cfg['host'];cfg.update(base=BASE[h],output=BASE[h]+'/maintenance/Data4Consolidation-20261206-a1/restore-'+cfg['role']+'-a1',archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive'if h==17 else'/mnt/disk4tb/Nmsdk-StructTrainExpArchive',job_id='Data4-full-restore-'+cfg['role']+'-20261206-a1')
 x=launch(h,BASE[h]+'/operators/data4-storage-c87b40a877f0-20261206',cfg['output'],'CONFIG='+repr(cfg)+'\n'+W,'Data4-full-restoration-test',memory=1024**3,wall=7200)
 save('tl-Data4-full-restoration-'+cfg['role']+'-launch-20261206.json',x);print(json.dumps(dict(host=h,**x)),flush=True)
