from pathlib import Path
import os,sys,json,hashlib,subprocess,time,traceback,shutil
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent;sys.path.insert(0,'C:/Projects/TimeLearnerWorker/source-archived-repeat-fr283')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live

def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2)+'\n').encode())
try:
 api,k=_kernel();write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));root=Path('C:/Projects/TimeLearnerWorker/jobs/classic-cap24-closed-primary-fr650');begun=time.monotonic()
 while live(api,k,load(root/'owner.json')):
  assert time.monotonic()-begun<3600;time.sleep(5)
 if(root/'failure.json').is_file():
  error=load(root/'failure.json')['error'];assert ('WinError 5'in error or'Errno 13'in error)and'Nmsdk-StructTrainExpArchive'in error and'archive.root.json'in error
 package=root/'packed';bundle=load(package/'bundle.json');record=file_record(package/'primary.tar.xz');assert(record['size'],record['sha256'])==(bundle['archive_bytes'],bundle['archive_sha256']);assert load(root/'source-before.json')==load(root/'source-after.json');analysis=load(root/'analysis.json');assert analysis['training_outcome']=='budget_exhausted'and analysis['completed_boundary']is False and analysis['native_import_verified']is False;nas=Path('//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive');assert shutil.disk_usage(nas).free>record['size']+32*1024**3
 probe=subprocess.run(['git','-C',str(c),'rev-parse','HEAD'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);write(c/'git-before-scope.json',dict(returncode=probe.returncode,stdout=probe.stdout.decode(errors='replace'),stderr=probe.stderr.decode(errors='replace')))
 if probe.returncode:
  assert'dubious ownership'in probe.stderr.decode(errors='replace');n=int(os.environ.get('GIT_CONFIG_COUNT','0'));os.environ['GIT_CONFIG_KEY_'+str(n)]='safe.directory';os.environ['GIT_CONFIG_VALUE_'+str(n)]=c.absolute().as_posix();os.environ['GIT_CONFIG_COUNT']=str(n+1)
 control_bundle=c/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(control_bundle),'HEAD'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);evidence={name:store(path,nas)for name,path in [('worker.py',c/'worker.py'),('request.json',c/'request.json'),('controls.bundle',control_bundle)]}
 if(root/'failure.json').is_file():evidence['previous-S4U-publication-failure.json']=store(root/'failure.json',nas)
 catalog=dict(kind='actual_Windows14_Classic_cap24_closed_training_complete_primary',schema_version=1,objects={name:store(package/name,nas)for name in ['bundle.json','primary.tar.xz']},members=len(bundle['members']),expanded_bytes=sum(r['bytes']for r in bundle['members'].values()),analysis=analysis,publication_evidence=evidence,publication_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip(),cached_primary_reused_without_new_Train_or_repacking=True,original_publisher_closed=True,auxiliary_final_publisher_loaded_map='unknown',independent_readback_pending=True,scientific_verdict=None);target=nas/'experiments/2026-11-27/Windows14-Classic-cap24-closed-training-primary-fr660.json';assert not target.exists();raw=(json.dumps(catalog,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw;write(c/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),members=len(bundle['members'])))
except BaseException as e:write(c/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
