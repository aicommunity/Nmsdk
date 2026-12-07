import sys,os
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
pub=json.loads((T/'tl-data4-complete-runtime-publications-20261207.json').read_bytes())['publish-delegated-Elder-runtime-a1'];objects={r['relative_path']:r['reference']for r in pub['result']['source_objects']};refs={n:objects['workspace/payload/'+n]for n in('result.json','bundle/bundle.json','bundle/primary.tar.xz')};refs['source-file-modes.json']=objects['workspace/source-file-modes.json'];O=BASE[17]+'/maintenance/Data4Consolidation-20261207-a1/restore-all-Elder-runtimes-a1';cfg=dict(output=O,package_files=refs,publication=pub['catalogue'])
w=r'''
from pathlib import Path
import sys,json,time,shutil,threading,traceback,stat,_thread
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-storage-9e89d045c98a-20261206';O=Path(CFG['output']);AR=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner import external_archive as ar
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import restore
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');assert shutil.disk_usage(O).free>=28*1024**3
lease=reg.reserve('Data4-real-all-Elder-runtimes-restoration-20261207-a1',[dict(path=str(O),access='write'),dict(path=str(AR),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=18*1024**3));stop=threading.Event()
def beat():
 while not stop.wait(10):
  reg.heartbeat(lease['token'],ttl_seconds=1200)
  if shutil.disk_usage(O).free<8*1024**3 or sum(p.stat().st_size for p in O.rglob('*')if p.is_file()and not p.is_symlink())>18*1024**3:_thread.interrupt_main();return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 P=O/'package';P.mkdir()
 for n,ref in CFG['package_files'].items():ar.materialize(ref,P/n,AR)
 metadata=json.loads((P/'result.json').read_bytes());idx=json.loads((P/'bundle/bundle.json').read_bytes());assert len(metadata['source_roots'])==388 and len(idx['members'])==3422 and idx['expanded_bytes']==13938836184
 r=restore(P/'result.json',O/'expanded',restore_links=True,archive_root=AR);assert r['archive_members_verified']==3422;expanded=O/'expanded';modes=json.loads((P/'source-file-modes.json').read_bytes());assert modes['original_source_roots']==metadata['source_roots'];assert set(modes['modes'])==set(idx['members'])
 for name,mode in modes['modes'].items():
  target=(expanded/name).resolve(strict=True);assert target.is_file()and target.is_relative_to(expanded)and type(mode)is int and mode&0o7000==0;target.chmod(mode);assert stat.S_IMODE(target.stat().st_mode)==mode
 assert all((expanded/label).is_dir()for label in metadata['source_roots'])
 acceptance=dict(kind='TimeLearner_all_Elder_runtime_restoration',schema_version=1,publication=CFG['publication'],package_files=CFG['package_files'],runtime_roots=388,files=3422,expanded_bytes=13938836184,restoration=r,rwx_modes_restored=len(modes['modes']),native_execution_performed=False,source_files_deleted=0,all_original_member_digests_verified=True,Data2_used=False)
 write_json_record(O/'acceptance-before-cache-retirement.json',acceptance,output_root=O)
 for p in(P,expanded):
  assert p.resolve(strict=True)==p and p.parent==O and not p.is_symlink()and not p.is_relative_to(AR);shutil.rmtree(p)
 acceptance['only_owned_restoration_caches_retired']=True;write_json_record(O/'result.json',acceptance,output_root=O);print(json.dumps(dict(completed=True,runtime_roots=388,files=3422,cache_retired=True)),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='All 388 real Elder runtime trees restored and modes checked; only this newly generated test expansion retired')
''';x=launch(17,BASE[17]+'/operators/data4-storage-9e89d045c98a-20261206',O,'CFG='+repr(cfg)+'\n'+w,'Data4-all-Elder-runtimes-full-restoration',memory=1024**3,wall=7200);save('tl-data4-all-Elder-runtimes-full-restore-launch-20261207.json',x);print(json.dumps(x))
