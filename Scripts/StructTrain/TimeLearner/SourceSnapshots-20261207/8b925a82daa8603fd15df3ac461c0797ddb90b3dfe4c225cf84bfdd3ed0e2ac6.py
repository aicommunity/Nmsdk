from tl_data4_ops_20261206 import *
cfg=json.loads((T/'tl-data4-delegated-Elder-runtime-config-20261207.json').read_bytes());cfg.update(base=BASE[11],actor=BASE[11]+'/operators/data4-storage-3e06363af0c7-20261206',output=BASE[11]+'/maintenance/Data4Consolidation-20261207-a1/retained-runtime-capsule-SMB-a2',delegate_parent='/mnt/disk4tb'+cfg['output'][len('/media/user/Data'):])
w=r'''
from pathlib import Path
import sys,json,time,threading,traceback,os,shutil,_thread,stat
B=Path(CFG['base']);A=Path(CFG['actor']);O=Path(CFG['output']);D=Path(CFG['delegate_parent']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
reg=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=reg.reserve('Data4-Elder-runtime-SMB-20261207-a2',[dict(path=str(O),access='write'),dict(path=str(B),access='read'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=64*1024**2));stop=threading.Event();active=False;W=None;faults=[]
def grant():
 x=json.loads((D/'ready.json').read_bytes());assert x['nonce']==CFG['nonce']and x['source_host']=='11'and time.time()-x['last_heartbeat_unix']<90 and not(D/'foreign-writer-closure.json').exists();return x
def beat():
 while not stop.wait(10):
  try:
   reg.heartbeat(lease['token'],ttl_seconds=1200)
   if shutil.disk_usage(O).free<4*1024**3+64*1024**2:raise RuntimeError('Elder_free_floor')
   if active:
    x=grant();assert sum(p.stat().st_size for p in W.rglob('*')if p.is_file())<=x['maximum_bytes']and shutil.disk_usage(W).free>=8*1024**3
  except BaseException as e:faults.append(repr(e));_thread.interrupt_main();return
t=threading.Thread(target=beat,daemon=True);t.start()
try:
 os.nice(10);deadline=time.monotonic()+7200
 while not(D/'ready.json').is_file():assert time.monotonic()<deadline,'delegated_workspace_not_ready';time.sleep(5)
 x=grant();W=D/'workspace';assert W.resolve(strict=True)==W and W.is_dir()and not any(W.iterdir());active=True
 roots={p.name:str(p)for p in sorted(B.iterdir())if p.is_dir()and not p.is_symlink()and p.name.startswith(('runtime','pkg-'))and not any(z in p.name.lower()for z in('axone','arbor'))};assert len(roots)==388
 modes={label+'/'+p.relative_to(Path(root)).as_posix():stat.S_IMODE(p.stat().st_mode)for label,root in roots.items()for p in Path(root).rglob('*')if p.is_file()}
 write_json_record(W/'source-file-modes.json',dict(kind='TimeLearner_runtime_file_modes',schema_version=1,modes=modes,original_source_roots=roots),output_root=W)
 write_json_record(O/'plan.json',dict(roots=roots,delegated_workspace=str(W),grant=x,source_files_deleted=0),output_root=O)
 result=create(roots,W/'payload',maximum_files=250000,maximum_bytes=256*1024**3,allow_internal_file_aliases=True,preserve_known_links=True,archive_root=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive'))
 assert not faults;grant();write_json_record(O/'result.json',dict(kind='TimeLearner_retained_runtime_capsule',host='11',roots=388,workspace=str(W),verification=result['verification'],source_files_deleted=0,source_namespace_unchanged=True,delegated_parent_nonce=CFG['nonce']),output_root=O);print(json.dumps(dict(completed=True,verification=result['verification'])),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),faults=faults,sources_deleted=0),output_root=O);raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Source and local control reservation released only after the bounded compressor closed; Data4 workspace remains reserved by its separate M40 owner')
'''
compile(w,'source','exec');(T/'tl_delegated_Elder_runtime_source_worker_20261207.py').write_text(w,encoding='utf-8');save('tl-data4-delegated-Elder-runtime-source-config-20261207.json',cfg)
x=launch(11,cfg['actor'],cfg['output'],'CFG='+repr(cfg)+'\n'+w,'Data4-Elder-runtime-to-owned-Data4-workspace',memory=2*1024**3,wall=21600);save('tl-data4-delegated-Elder-runtime-source-launch-20261207.json',x);print(json.dumps(x))
