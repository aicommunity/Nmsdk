from pathlib import Path
import os,sys,json,hashlib,subprocess,sqlite3,tarfile,io,stat,threading,time,traceback,shutil
BASE=Path('/home/user/timelearner-refactor');TOOL=BASE/'source-composite-archive-root-elder-a1';JOB='s02-composite-archive-a1-static-retirement';OUT=BASE/'readbacks'/JOB;RUNTIME=BASE/'runtime-s07-composite-archive-elder-normal-a1';EVIDENCE=BASE/'evidence-composite-archive-elder-normal-a1';PIN='9b9a38f1a5d8842ada5e167d9bdbf33bd24b6381';PREFIX='Reports/StructTrain/TimeLearner/s07-composite-archive-elder-normal-a1'
TARGET_NAMES=['libRdk-CvBasicLib.qt.a','librdk.static.qt.a','libNmsdk-MotionControlLib.core.a','libRdk-HardwareLib.qt.a','libRdk-BasicLib.qt.a','libgtest.a','libNmsdk-PulseLib.core.a'];TARGETS=[RUNTIME/'Lib.CMake'/n for n in TARGET_NAMES]
PROTECTED=[BASE/'runtime-s07-matched-codec-elder-a1',BASE/'runtime-s07-matched-omission-elder-a4',BASE/'runtime-integrated-acceptance-normal-a1'];RESOURCES=BASE/'source-composite-archive-bin-elder-a1';SOURCE=BASE/'source-integrated-acceptance-normal-a1';BUILD=BASE/'build-integrated-acceptance-normal-a1'
sys.dont_write_bytecode=True;sys.path.insert(0,str(TOOL));os.environ['GIT_OPTIONAL_LOCKS']='0';os.environ['GIT_NO_LAZY_FETCH']='1'
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.worker_dependency import inspect_worker_dependency
from Scripts.StructTrain.TimeLearner.runtime import source_closure
OUT.mkdir(exist_ok=False);registry=Reservations.open_existing(BASE/'resource-reservations.sqlite3');token=None;thread=None;stop=threading.Event();errors=[];passed=False;deleted=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,value):(OUT/name).write_text(json.dumps(value,indent=2)+'\n')
def info(p):
 s=p.lstat();return {'device':s.st_dev,'inode':s.st_ino,'mode':s.st_mode,'uid':s.st_uid,'links':s.st_nlink,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'allocated_bytes':s.st_blocks*512}
def record(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def inventory(p):return {v.relative_to(p).as_posix():record(v) for v in p.rglob('*') if v.is_file()}
def canonical(p):
 assert p.resolve(strict=True)==p and p.is_relative_to(BASE)
 while p!=BASE:assert not p.is_symlink();p=p.parent
 return True
def metadata():
 c=sqlite3.connect('file:'+str(BASE/'resource-reservations.sqlite3')+'?mode=ro',uri=True)
 try:return dict(c.execute('select key,value from metadata'))
 finally:c.close()
def guard():
 assert not errors and shutil.disk_usage(BASE).free>=512*1024**2
 if token:registry.validate_paths(token)
def process_guard(label):
 own=json.loads(os.environ.get('TIMELEARNER_OWNED_LAUNCH_ANCESTORS','{}'));own[str(os.getpid())]=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19];matches=[];unknown=[];baseline=[];other=0
 for d in Path('/proc').iterdir():
  if not d.name.isdigit():continue
  try:
   if d.stat().st_uid!=os.getuid():other+=1;continue
   ticks=(d/'stat').read_text().rsplit(') ',1)[1].split()[19]
   if own.get(d.name)==ticks:continue
   values=[];unread=[]
   for channel in ['cmdline','maps']:
    try:values.append((channel,(d/channel).read_bytes().replace(b'\0',b' ').decode(errors='replace')))
    except PermissionError:unread.append(channel)
   for channel in ['cwd','exe']:
    try:values.append((channel,os.readlink(d/channel)))
    except PermissionError:unread.append(channel)
   try:
    for fd in (d/'fd').iterdir():
     try:values.append(('fd:'+fd.name,os.readlink(fd)))
     except FileNotFoundError:pass
   except PermissionError:unread.append('fd')
   found=[{'channel':k,'value':v} for k,v in values if str(RUNTIME) in v]
   if found:matches.append({'pid':int(d.name),'ticks':ticks,'matches':found})
   if unread:
    row={'pid':int(d.name),'ticks':ticks,'comm':(d/'comm').read_text().strip(),'cmdline':[v for k,v in values if k=='cmdline'],'cgroup':(d/'cgroup').read_text().strip(),'unreadable':unread}
    if (d.name,ticks) in [('2727457','140328744'),('2728914','140329352')]:baseline.append(row)
    else:unknown.append(row)
  except (FileNotFoundError,ProcessLookupError):pass
 report={'matched_A1_runtime':matches,'unrecognized_unreadable_current_uid_contexts':unknown,'exact_baseline_helpers':baseline,'own_launch_ancestry':own,'other_uid_OS_contexts_not_fully_scanned':other};write('process-guard-'+label+'.json',report);assert not matches and not unknown,report
 rows=registry.inspect()['leases'];assert not any(v['state']=='held' and v['token']!=token for v in rows)
 state=inspect_worker_dependency(BASE/'readbacks/s07-composite-archive-elder-normal-a1-container',registry,'s07-composite-archive-elder-normal-a1');assert state['state']=='ready';write('A1-closure-'+label+'.json',state)
(OUT/'producer.py').write_bytes(Path(__file__).read_bytes())
try:
 for p in [RUNTIME,EVIDENCE,TOOL,RESOURCES,SOURCE,BUILD,*PROTECTED]:canonical(p)
 beforeMeta=metadata();write('registry-metadata-before.json',beforeMeta)
 assert subprocess.check_output(['git','-C',str(EVIDENCE),'rev-parse','refs/heads/evidence']).decode().strip()==PIN
 raw=subprocess.check_output(['git','-C',str(EVIDENCE),'show',PIN+':'+PREFIX+'/primary.tar.xz']);assert hashlib.sha256(raw).hexdigest()=='f0c51e899db7a6ad91e138235bd2997b0387d12ac677d55aa844d4056e9e01ff'
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r:xz') as archive:
  frozenRuntime=json.load(archive.extractfile('s07-composite-archive-elder-normal-a1/observer/runtime-current-postclosure.json'));terminal=json.load(archive.extractfile('s07-composite-archive-elder-normal-a1/worker/terminal.json'));source=json.load(archive.extractfile('s07-composite-archive-elder-normal-a1/observer/source-postclosure.json'));junit=archive.extractfile('s07-composite-archive-elder-normal-a1/worker/composite-native-14/native.xml').read()
 assert terminal['composite_archive_gate_passed'] is False and terminal['built'] is True and terminal['audited_completed_cpp_cases']==112 and terminal['actual_audited_assertion_passed_cpp_cases']==111 and b'EncodeVerificationProtocol(f.protocol)' in junit and source['root']['head']=='d433acf6ed250e7ed5da781970b3963a51c56a26'
 lease=registry.reserve(JOB,[{'path':str(p),'access':'write'} for p in [RUNTIME,OUT]]+[{'path':str(p),'access':'read'} for p in [TOOL,EVIDENCE,RESOURCES,SOURCE,BUILD,*PROTECTED]],ttl_seconds=120,demands={'slots':1,'memory_bytes':512*1024**2,'disk_bytes':64*1024**2});token=lease['token'];write('reservation.json',lease)
 def heartbeat():
  while not stop.wait(2):
   try:registry.heartbeat(token,ttl_seconds=120);registry.validate_paths(token)
   except BaseException as e:errors.append(str(e));return
 thread=threading.Thread(target=heartbeat,daemon=True);thread.start();process_guard('initial');guard()
 before=inventory(RUNTIME);assert before==frozenRuntime;write('runtime-historical-before.json',before);protected={str(p):inventory(p) for p in PROTECTED};resources=inventory(RESOURCES);sourceBefore=source_closure(SOURCE);cacheBefore=record(BUILD/'CMakeCache.txt');write('protected-before.json',protected);write('resources-before.json',resources);write('source-cache-before.json',{'source':sourceBefore,'CMakeCache':cacheBefore})
 assert {p.name for p in (RUNTIME/'Lib.CMake').glob('*.a')}==set(TARGET_NAMES)
 planned=[]
 for p in TARGETS:
  canonical(p);s=info(p);assert stat.S_ISREG(s['mode']) and s['uid']==os.getuid() and s['links']==1
  with p.open('rb') as stream:assert stream.read(8)==b'!<arch>\n'
  row={'path':str(p),'relative':p.relative_to(RUNTIME).as_posix(),'identity':s,'sha256':sha(p),'historical_artifact_commit':PIN,'historical_member':'s07-composite-archive-elder-normal-a1/observer/runtime-current-postclosure.json'};assert before[row['relative']]=={'bytes':s['bytes'],'sha256':row['sha256']};planned.append(row)
 write('approved-exact-retirement-plan.json',planned);freeBefore=shutil.disk_usage(BASE).free
 parentfd=os.open(RUNTIME/'Lib.CMake',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:
  for index,row in enumerate(planned):
   guard();process_guard(str(index));p=Path(row['path']);assert info(p)==row['identity'] and sha(p)==row['sha256']
   fd=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parentfd)
   try:
    s=os.fstat(fd);assert s.st_ino==row['identity']['inode'] and s.st_dev==row['identity']['device'] and s.st_nlink==1 and stat.S_ISREG(s.st_mode)
    with os.fdopen(os.dup(fd),'rb') as stream:assert stream.read(8)==b'!<arch>\n'
    with (OUT/'unlink-journal.jsonl').open('a') as stream:stream.write(json.dumps({'event':'unlink_prepared',**row})+'\n');stream.flush();os.fsync(stream.fileno())
    check=os.stat(p.name,dir_fd=parentfd,follow_symlinks=False);assert check.st_ino==s.st_ino and check.st_mtime_ns==s.st_mtime_ns and check.st_size==s.st_size
    os.unlink(p.name,dir_fd=parentfd);deleted.append(row)
    with (OUT/'unlink-journal.jsonl').open('a') as stream:stream.write(json.dumps({'event':'unlinked','path':str(p),'inode':s.st_ino,'sha256':row['sha256']})+'\n');stream.flush();os.fsync(stream.fileno())
   finally:os.close(fd)
 finally:os.close(parentfd)
 after=inventory(RUNTIME);expected={k:v for k,v in before.items() if k not in {row['relative'] for row in planned}};assert after==expected and all(not p.exists() for p in TARGETS)
 assert protected=={str(p):inventory(p) for p in PROTECTED} and resources==inventory(RESOURCES) and sourceBefore==source_closure(SOURCE) and cacheBefore==record(BUILD/'CMakeCache.txt')
 write('runtime-after-retirement.json',after);write('protected-after.json',{str(p):inventory(p) for p in PROTECTED});write('resources-after.json',inventory(RESOURCES));write('source-cache-after.json',{'source':source_closure(SOURCE),'CMakeCache':record(BUILD/'CMakeCache.txt')})
 write('result.json',{'retired_regular_AR_files':len(deleted),'logical_bytes':sum(r['identity']['bytes'] for r in deleted),'allocated_bytes':sum(r['identity']['allocated_bytes'] for r in deleted),'free_before':freeBefore,'free_after':shutil.disk_usage(BASE).free,'historical_runtime_manifest_preserved_as_historical_not_current':True,'runtime_unchanged_after_retirement':False,'ELF_INI_all_other_files_unchanged':True,'protected3runtimes_resources_source_common_build_unchanged':True,'unique_primary_or_ELF_orINI_or_source_deleted':False,'new_compiler_model_or_numerical_execution':False});passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()});print('FAILED',str(error),flush=True)
finally:
 stop.set()
 if thread:thread.join(timeout=10)
 write('terminal.json',{'static_AR_retirement_passed':passed,'retired_files':len(deleted),'heartbeat_errors':errors,'scientific_verdict':None,'whole_plan_complete':False})
 write('registry-metadata-before-after.json',{'before':beforeMeta if 'beforeMeta' in globals() else None,'after':metadata(),'unchanged':beforeMeta==metadata() if 'beforeMeta' in globals() else None})
 print('FINISHED',passed,len(deleted),flush=True)
raise SystemExit(0 if passed else 1)