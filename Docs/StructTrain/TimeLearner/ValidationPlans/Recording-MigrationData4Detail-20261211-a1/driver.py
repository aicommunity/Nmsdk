import os,sys,json,hashlib
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());source=Path(q['source']);out=Path(q['output']);assert not out.exists()
sys.path.insert(0,q['helper_source'])
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
for name,sha in q['controls'].items():assert file_record(control/name)['sha256']==sha
def check_source():
 roles=json.loads((control/'sources.json').read_bytes());expected={}
 for role in roles:
  prefix='' if role['relative']=='root' else role['relative']+'/'
  projection=role['projection']
  for name,value in projection['inventory'].items():
   if any(name.startswith(p) if p.endswith('/') else name==p for p in projection['prefixes']):expected[prefix+name]=value['sha256']
 names={p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file() and '.git' not in p.relative_to(source).parts}
 assert names==set(expected),'python_source_namespace_changed'
 for name,sha in expected.items():assert file_record(source/name)['sha256']==sha
import ctypes as C
sectors=C.c_ulong();bytes_per_sector=C.c_ulong();free_clusters=C.c_ulong();total_clusters=C.c_ulong()
C.windll.kernel32.GetDiskFreeSpaceW.argtypes=[C.c_wchar_p]+[C.POINTER(C.c_ulong)]*4
assert C.windll.kernel32.GetDiskFreeSpaceW(str(out.anchor),C.byref(sectors),C.byref(bytes_per_sector),C.byref(free_clusters),C.byref(total_clusters))
cluster=sectors.value*bytes_per_sector.value;assert cluster>0
def budget(_=None):
 import shutil
 assert shutil.disk_usage(out.anchor).free>=16*1024**3
 total=0
 if out.exists():
  for parent,dirs,files in os.walk(out):
   total+=cluster*(len(dirs)+len(files))
   for name in files:
    try:size=(Path(parent)/name).stat().st_size
    except FileNotFoundError:continue
    total+=((size+cluster-1)//cluster)*cluster
 assert total<512*1024**2
budget()
check_source();before=source_closure(source/'Rdk');out.mkdir();accepted=False
manifest=dict(schema_version=2,windows_source_root=str(source/'Rdk'),source_closure=before,executable=file_record(Path(sys.executable)),app_ini=file_record(control/'request.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=[],loaded_process_files=None,windows_backend=file_record(Path(backend.__file__)),build_flags=dict(role='published_migration_LT_detail',native_execution=False,windows_backend_sha256=file_record(Path(backend.__file__))['sha256']),loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
try:
 args=['-B',str(control/'stage.py'),q['helper_source'],str(out/'process/owned-process.json'),sys.executable,'-I','-B',str(control/'render.py')]
 result=execute(manifest,args,out,out/'process',memory_bytes=2*1024**3,maximum_processes=32,maximum_wall_seconds=1800,lock_file='C:/nmrec-windows/locks/legacy-migration.lock',monitor=budget)
 with (out/'process-result.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
 assert result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed']
 assert (out/'process/stderr.log').read_bytes()==b'', 'migration_reader_cleanup_or_runtime_diagnostics'
 assert source_closure(source/'Rdk')==before
 check_source()
 for name,sha in q['controls'].items():assert file_record(control/name)['sha256']==sha
 accepted=True
finally:
 with (out/'terminal.json').open('x',encoding='utf-8') as stream:json.dump(dict(execution='completed' if accepted else 'failed',native_execution=False,full_R1_R4_acceptance=False,scientific_verdict=None),stream,indent=2)
