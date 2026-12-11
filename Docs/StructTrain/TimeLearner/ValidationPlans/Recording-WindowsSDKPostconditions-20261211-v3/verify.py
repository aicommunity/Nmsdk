import sys,json,gzip,hashlib,os
from pathlib import Path
control=Path(__file__).parent;q=json.loads((control/'request.json').read_bytes());sdk=Path(q['sdk_root']);out=Path(q['output']);source=sdk/'source';runtime=sdk/'runtime'
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
assert out.is_dir()
def inventory(root):
 values={}
 for parent,dirs,files in os.walk(root):
  dirs[:]=[d for d in dirs if d!='.git']
  for name in dirs+files:
   p=Path(parent)/name;assert not p.is_symlink() and not p.is_junction()
  for name in files:
   if name=='.git':continue
   p=Path(parent)/name;r=file_record(p);values[p.relative_to(root).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
 return values
def read_gzip(path):
 with gzip.open(path,'rb') as stream:return json.load(stream)
for name,sha in q['evidence'].items():assert file_record(sdk/'readback'/name)['sha256']==sha
build_q=json.loads(Path(q['build_request']).read_bytes());assert file_record(Path(q['build_request']))['sha256']==q['build_request_sha256']
for stage in ('configure','build'):
 result=json.loads((sdk/'readback'/(stage+'-result.json')).read_bytes())
 assert result['execution']=='completed' and result['returncode']==0 and result['validity']=='valid' and result['all_processes_closed']
assert source_closure(source)==json.loads((sdk/'readback/source-closure-before.json').read_bytes())
assert inventory(source)==read_gzip(sdk/'readback/source-before.json.gz')
for path,expected in read_gzip(sdk/'readback/dependencies-before.json.gz').items():
 print('verifying dependency tree',path,flush=True)
 assert inventory(Path(path))==expected,'windows_dependencies_changed:'+path
for record in build_q['tools'].values():assert file_record(Path(record['path']))==record
cache=dict(line.split('=',1) for line in (sdk/'build/CMakeCache.txt').read_text(encoding='utf-8').splitlines() if '=' in line and not line.startswith('//'))
assert '/O2' in cache['CMAKE_CXX_FLAGS_RELEASE:STRING'].split()
assert '/EHsc' in cache['CMAKE_CXX_FLAGS:STRING'].split()
profile=json.loads((sdk/'readback/console-link-profile.json').read_bytes());assert profile['private_gflags_resolved'] is True
namespace=inventory(runtime)
executables={}
for name in ('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe'):
 files=list(runtime.rglob(name));assert len(files)==1;executables[name]=file_record(files[0])
with gzip.open(out/'runtime-files.json.gz','wb') as stream:stream.write(json.dumps(namespace).encode())
value=dict(kind='recording_windows_sdk_post_build_verification',schema_version=1,execution='completed',full_sdk_built=True,
 source_build_attempt=build_q['job_id'],source_commit=build_q['source_commit'],source_closure=source_closure(source),
 original_attempt_execution='failed',original_failure='controller variable dependencies shadowed by link dependency list after successful compilation',
 build_processes_closed=True,source_namespace_unchanged=True,dependencies_unchanged=True,compiler_tools_unchanged=True,
 normal_release_O2=True,executables=executables,testsRun=0,scope='independent read-only completion of failed controller postconditions; no rebuild or native tests',
 full_R1_R4_acceptance=False,scientific_verdict=None)
with (out/'verification.json').open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2)
print('Read-only SDK postconditions verified')
