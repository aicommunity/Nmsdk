from tl_remote_api_20261130 import *
import shutil
j='Elder-portable-Pulse0d-SDK-prepare-20261130';D=T/(j+'-controls');D.mkdir();old=T/'Jump12-observer-profiles-sdk-20261130-controls'
for n in ['root-source.pack','root-projection.json','git_source_restore.py']:shutil.copyfile(old/n,D/n)
w=r'''from pathlib import Path
import datetime,gc,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,threading,time,traceback
sys.dont_write_bytecode=True;os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']='/mnt/disk4tb/Nmsdk-StructTrainExpArchive'
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/timelearner-refactor');M=B/'readbacks'/q['job_id'];data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');O=data/'experiments/timelearner'/q['job_id'];SDK=B/'source-ported-Jump12-Pulse0d-20261130';RT=B/'runtime-ported-Jump12-Pulse0d-20261130';A=Path(q['actor']);sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,applied_loader_environment,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
assert all(not p.exists()and p.resolve()==p for p in [M,O,SDK,RT]);assert 'VERSION_ID="22.04"'in Path('/etc/os-release').read_text();assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';arc=Path(os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']);assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';catp=arc/q['catalogue'];assert file_record(catp)['sha256']==q['catalogue_sha256'];cat=load(catp);assert cat['members']==7135
for n,rec in q['control_inputs'].items():assert file_record(C/n)['size']==rec['size']and file_record(C/n)['sha256']==rec['sha256']
assert shutil.disk_usage(B).free>=2*1024**3+512*1024**2 and shutil.disk_usage(data).free>=34*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');assert pool.inspect()['reserved']['slots']==0;lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(arc,'read'),(Path(q['old_packet_root']),'read'),(M,'write'),(SDK,'write'),(RT,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2));vol=None;thread=None;stop=threading.Event();errors=[]
try:
 vol=volume.reserve(q['job_id']+'-cache',[dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(disk_bytes=2*1024**3));M.mkdir();O.mkdir();write(M/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit'])
 def guard():
  assert not errors and not(C/'cancel.request').exists();assert shutil.disk_usage(B).free>=2*1024**3 and shutil.disk_usage(data).free>=32*1024**3;assert sum(_allocated_output_bytes(p)for p in [M,SDK,RT]if p.exists())<=512*1024**2 and _allocated_output_bytes(O)<=2*1024**3;pool.heartbeat(lease['token'],ttl_seconds=600);volume.heartbeat(vol['token'],ttl_seconds=600)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();(O/'packet').mkdir();shutil.copyfile(resolve(cat['bundle'],arc),O/'packet/bundle.json');write(O/'packet/primary.tar.xz.archive.json',cat['primary']);rest=restore_native_bundle(O/'packet/bundle.json',O/'restored',compatibility=RETAIN_ALIASES);assert rest['archive_members_verified']==7135;R=O/'restored';original=load(R/'runtime-manifest.json');assert original['source_closure']['root']['head']==q['root_commit']and original['source_closure']['Libraries/Nmsdk-PulseLib']['head']==q['pulse_commit'];write(M/'original-runtime-binding.json',dict(catalogue=file_record(catp),original_manifest=file_record(R/'runtime-manifest.json'),manifest=original));guard()
 spec=importlib.util.spec_from_file_location('source_restore',C/'git_source_restore.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);declaration=load(Path(q['old_packet_root'])/'source-declaration.json');root=load(C/'root-projection.json');expected={};restored=[]
 for row in declaration['variants']['candidate']:
  relative=row['relative'];projection=root if relative=='root'else row['projection'];target=SDK if relative=='root'else SDK/relative;restored.append(dict(relative=relative,result=module.restore_repository(target,projection,C if relative=='root'else q['old_packet_root'])));prefix=''if relative=='root'else relative+'/';expected.update({prefix+n:{k:r[k]for k in ['bytes','sha256']}for n,r in projection['inventory'].items()if module.selected(n,projection['prefixes'])});guard()
 archived={n.removeprefix('SDK-source/'):{'bytes':v['bytes'],'sha256':v['sha256']}for n,v in load(O/'packet/bundle.json')['members'].items()if n.startswith('SDK-source/')};assert expected==archived,'source_projection_differs_from_compiled_archive'
 actual={}
 for folder,dirs,names in os.walk(SDK):
  dirs[:]=[n for n in dirs if n!='.git']
  for name in names:
   if name=='.git':continue
   p=Path(folder)/name;assert not p.is_symlink();rec=file_record(p);actual[p.relative_to(SDK).as_posix()]=dict(bytes=rec['size'],sha256=rec['sha256'])
 assert actual==expected and source_closure(SDK)==original['source_closure'];write(M/'source-restore.json',restored);write(M/'source-namespace.json',actual);RT.mkdir();(RT/'lib').mkdir();aliases=[]
 for name in ['NeuroModelerConsole','Test_PulseLib_CandidateWindowPolicy','Test_PulseLib_StorageComponents']:
  shutil.copyfile(R/'native-runtime'/name,RT/name);(RT/name).chmod(0o755)
 bundle=load(O/'packet/bundle.json');allfiles={}
 for n,r in bundle['members'].items():
  if n.startswith('actual-loaded-files/'):allfiles.setdefault(r['sha256'],R/n)
 for rec in original['resolved_libraries']:
  name=Path(rec['path']).name
  if name in ['libc.so.6','libm.so.6','libpthread.so.0','libdl.so.2','librt.so.1','ld-linux-x86-64.so.2']:continue
  p=allfiles[rec['sha256']];assert file_record(p)['sha256']==rec['sha256'];target=RT/'lib'/name;shutil.copyfile(p,target);text=subprocess.check_output(['/usr/bin/readelf','-d',str(target)],text=True,env=dict(os.environ,LC_ALL='C'));match=re.search(r'\(SONAME\).*\[([^\]]+)\]',text)
  if match:
   alias=RT/'lib'/match.group(1);assert alias.parent==RT/'lib'
   if alias!=target:
    if alias.exists():assert file_record(alias)['sha256']==rec['sha256']
    else:shutil.copyfile(target,alias)
   aliases.append(dict(original=rec,destination=file_record(target),SONAME=match.group(1),alias=file_record(alias),regular_byte_copy=True))
 oldroot='/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130';ini=(R/'native-runtime/NeuroModelerConsole.ini').read_text();assert ini.count(oldroot)==4;ini=ini.replace(oldroot,str(SDK));(RT/'NeuroModelerConsole.ini').write_text(ini,'utf8');compiler=R/'build-provenance/compiler-x86_64-linux-gnu-g++-11';assert file_record(compiler)['sha256']==original['compiler']['sha256'];shutil.copyfile(compiler,RT/'compiled-with-g++11');manifest=dict(schema_version=2,source_closure=source_closure(SDK),executable=file_record(RT/'NeuroModelerConsole'),app_ini=file_record(RT/'NeuroModelerConsole.ini'),build_flags=original['build_flags'],compiler=dict(file_record(RT/'compiled-with-g++11'),version=original['compiler']['version']),loader_environment=dict(LD_LIBRARY_PATH=str(RT/'lib')),loaded_process_files=None)
 assert manifest['executable']['sha256']==original['executable']['sha256']
 with applied_loader_environment(manifest):manifest['resolved_libraries']=resolved_libraries(RT/'NeuroModelerConsole')
 manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);verify_runtime(manifest);write(M/'Console-runtime.json',manifest);write(M/'library-aliases.json',aliases);write(M/'native-cli.json',inspect_native_cli(manifest,['preflight','train','physical-model-export','physical-model-evaluate'],require_file_source=True));assert _source_snapshot(A,q['actor_commit'])==before and source_closure(SDK)==original['source_closure'];guard();write(M/'terminal.json',dict(execution='completed',source_files=len(actual),source_closure_verified=True,executable_bytes_equal_original=True,SDK_source=str(SDK),runtime= file_record(M/'Console-runtime.json'),runtime_fingerprint=manifest['runtime_fingerprint'],native_cli_advertisement_verified=True,native_preflight_pending=True,scientific_worker_admitted=False,original_existing_SDKs_unchanged=True,source_unchanged=True,new_Train=False,original_Trace_and_archive_retained=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),scientific_verdict=None))
except BaseException as e:write(M/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_archive_retained=True,existing_SDKs_unchanged=True,new_Train=False));raise
finally:
 stop.set()
 if thread:thread.join(15)
 if vol:volume.release(vol['token'],note='Private archived-runtime preparation stopped; original primary retained.')
 pool.release(lease['token'],note='Private Ubuntu22 code/runtime projection closed; no scientific model executed.')
''';ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');P=Path('X:/Nmsdk-StructTrainExpArchive/experiments/2026-11-30/Jump12-ClassicRs-Gen-complete-Train-primary-20261130.json');q=dict(kind='timelearner_Elder_private_portable_current_SDK_preparation',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/timelearner-refactor/operators/fleet-workspace-466-20261130',actor_commit='466cd421783e11753b544e2fd92c1b24d5e7fc86',root_commit='4e82bc644b9e8447c5714e8c76cb145710ef7848',pulse_commit='0d001c5cd3d658bd96c6d49efc3bcda8d4fcfdb8',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),old_packet_root='/mnt/disk2tb/Nmsdk-StructTrainExpData/cache/timelearner/Declared-envelope-source-packets-fr1561',catalogue='experiments/2026-11-30/'+P.name,catalogue_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),control_inputs={n:dict(size=(D/n).stat().st_size,sha256=hashlib.sha256((D/n).read_bytes()).hexdigest())for n in ['root-projection.json','root-source.pack','git_source_restore.py']},new_Train=False);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print('prepared controls',D)
