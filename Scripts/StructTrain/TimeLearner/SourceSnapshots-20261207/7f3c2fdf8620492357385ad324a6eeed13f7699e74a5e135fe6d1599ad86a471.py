from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,traceback
sys.dont_write_bytecode=True
p=argparse.ArgumentParser();p.add_argument('--controls',required=True);c=Path(p.parse_args().controls).resolve(strict=True);q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir()
sys.path.insert(0,str(Path(q['worker_root'])/'source-portable-replay-fr1067'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
def write(name,value):(out/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf8')
try:
 api,k=_kernel();write('owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
 assert shutil.disk_usage(q['worker_root']).free>=q['minimum_free_bytes']+q['maximum_new_bytes']
 frozen=out/'frozen-controls';frozen.mkdir()
 for name in ['.gitattributes','sdk-build.py','worker-workspace.py','specification-template.json','request.json','worker.py','dispatch-command.txt']:
  shutil.copyfile(c/name,frozen/name)
 spec=json.loads((frozen/'specification-template.json').read_bytes());namespace_path=Path(spec['source_namespace_path']);raw=namespace_path.read_bytes();assert hashlib.sha256(raw).hexdigest()==spec['source_namespace_sha256']
 inventory=json.loads(raw);assert len(inventory)==spec['expected_source_files']
 namespace={name:dict(bytes=row['size'],sha256=row['sha256'])for name,row in inventory.items()}
 namespace_raw=(json.dumps(namespace,sort_keys=True,indent=2)+'\n').encode();(frozen/'source-namespace.json').write_bytes(namespace_raw)
 r=subprocess.run(['git','-C',spec['source_root'],'hash-object','-w','--stdin'],input=namespace_raw,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120);assert r.returncode==0,r.stderr.decode(errors='replace');spec['namespace_git_blob']=r.stdout.decode().strip()
 (frozen/'specification.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf8')
 for args in [['init','-b','codex/'+out.name],['config','user.name','TimeLearner worker'],['config','user.email','timelearner@localhost'],['config','gc.auto','0'],['config','maintenance.auto','false'],['add','.'],['commit','-qm','Freeze actual scheduled-user SDK build inputs with exact namespace, historical cache flags and new isolated outputs']]:
  r=subprocess.run(['git','-C',str(frozen),*args],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120);assert r.returncode==0,r.stderr.decode(errors='replace')
 write('controls-commit.json',dict(commit=subprocess.check_output(['git','-C',str(frozen),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip()))
 with(out/'stdout.log').open('wb')as stdout,(out/'stderr.log').open('wb')as stderr:
  r=subprocess.run([sys.executable.replace('pythonw.exe','python.exe'),'-B','-X','utf8',str(frozen/'sdk-build.py'),'--specification',str(frozen/'specification.json'),'--worker-root',q['worker_root']],stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW,timeout=9000)
 write('builder-returncode.json',dict(returncode=r.returncode))
 terminal=json.loads((Path(spec['output_root'])/'terminal.json').read_bytes());assert r.returncode==0 and terminal['build_accepted']
 cache={}
 for line in(Path(spec['build_root'])/'CMakeCache.txt').read_text().splitlines():
  if line and not line.startswith(('#','//'))and '='in line and ':'in line.split('=',1)[0]:
   key,value=line.split('=',1);cache[key.split(':',1)[0]]=value
 assert all(cache[key]==value for key,value in spec['additional_cache_definitions'].items())
 assert Path(cache['NMSDK_DEPLOY_ROOT'])==Path(spec['runtime_root'])and Path(cache['NMSDK_RESOURCE_ROOT'])==Path(spec['source_root'])/'Bin'
 write('terminal.json',dict(execution='completed',validity='isolated_SDK_built_with_actual_cache_flags',build=terminal,source_root=spec['source_root'],runtime_root=spec['runtime_root'],cache_flags_verified=spec['additional_cache_definitions'],native_tests_run=False,scientific_worker_admitted=False,new_Train=False))
except BaseException as error:write('failure.json',dict(error=str(error),traceback=traceback.format_exc(),new_Train=False));raise
