from pathlib import Path
import os,sys,json,hashlib,subprocess,ctypes as C,threading,time,traceback,msvcrt
from ctypes import wintypes as W
assert sys.argv[1:]==['--execute-reviewed-compiler-ab']
sys.dont_write_bytecode=True;sys.stdout.reconfigure(encoding='utf-8');os.environ['GIT_NO_LAZY_FETCH']='1'
BASE=Path('C:/Projects/TimeLearnerWorker');SOURCE=BASE/'source-fixture-identity-windows-a2';BUILD=BASE/'build-fixture-identity-windows-a2';JOB='windows-composite-compile-a4-control';OUT=BASE/'jobs'/JOB
SPEC=BASE/'windows-composite-compile-a4-control-plan.json';spec=json.loads(SPEC.read_text(encoding='utf-8'));assert spec['job']==JOB and spec['root']=='d433acf6ed250e7ed5da781970b3963a51c56a26' and spec['pulse']=='f925e37247bb987980fce80da47831a1c31d04c9'
TOOLS=BASE/'source-windows-job-drain-034-api-a1';OUT.mkdir(exist_ok=False);sys.path.insert(0,str(TOOLS))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows,execute
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.validation import package_fingerprint
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True);openjob=kernel.OpenJobObjectW;openjob.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);openjob.restype=W.HANDLE;openprocess=kernel.OpenProcess;openprocess.argtypes=(W.DWORD,W.BOOL,W.DWORD);openprocess.restype=W.HANDLE
stop=threading.Event();bound=threading.Event();identities={};gaps=[];timeline=[];observer=None;manifest=None;passed=False;result=None;frozen={};cache={};source=None;original=None
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024**2),b''):h.update(block)
 return h.hexdigest()
def record(p):return {'bytes':p.stat().st_size,'sha256':sha(p)}
def inventory(p):return {f.relative_to(p).as_posix():record(f) for f in p.rglob('*') if f.is_file()}
def write(name,data):
 p=OUT/name;assert not p.exists();p.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def cache_records():
 return {name:record(BUILD/name) for name in ('CMakeCache.txt','build.ninja','.ninja_log','.ninja_deps','CMakeFiles/rules.ninja','CMakeFiles/VerifyGlobs.cmake','CMakeFiles/cmake.verify_globs') if (BUILD/name).is_file()}
def job_state(name):
 C.set_last_error(0);h=openjob(4,False,name)
 if h:
  try:return {'state':'openable','pids':api.pids(h)}
  finally:api.close(h)
 assert C.get_last_error()==2;return {'state':'absent','pids':[],'winerror':2}
def observe():
 observer_api=_Windows();h=None;last=None;start=time.monotonic();procout=OUT/'compiler-process'
 try:
  while not stop.is_set():
   if h is None and (procout/'request.json').is_file():
    try:
     request=load(procout/'request.json');assert request['runtime']['runtime_fingerprint']==manifest['runtime_fingerprint'] and request['memory_bytes']==spec['memory_bytes'] and request['maximum_processes']==32
     C.set_last_error(0);candidate=openjob(4,False,request['job_name'])
     if candidate:h=candidate
     elif C.get_last_error()!=2:raise OSError(C.get_last_error(),'own_job_open')
    except (OSError,ValueError,KeyError):pass
   if h:
    pids=observer_api.pids(h);current=[]
    for pid in pids:
     ph=openprocess(0x1000|0x100000,False,pid)
     if not ph:
      gaps.append({'operation':'OpenProcess','pid':pid,'winerror':C.get_last_error(),'elapsed':time.monotonic()-start});continue
     try:
      belongs=observer_api.W.BOOL();observer_api.check(observer_api.in_job(ph,h,C.byref(belongs)));assert belongs.value,'process_not_in_own_job'
      if not observer_api.running(ph):continue
      identity=observer_api.identity(ph);key=(pid,identity['creation_filetime']);before=observer_api.identity(ph);assert before==identity
      if key not in identities:
       item={'pid':pid,**identity,'executable_file':file_record(Path(identity['executable'])),'first_seen_elapsed':time.monotonic()-start,'last_seen_elapsed':time.monotonic()-start,'own_job_membership_checked':True}
       assert observer_api.identity(ph)==identity;identities[key]=item
      identities[key]['last_seen_elapsed']=time.monotonic()-start;current.append({'pid':pid,'creation_filetime':identity['creation_filetime']})
     except BaseException as error:gaps.append({'operation':'pinned_identity','pid':pid,'reason':str(error),'elapsed':time.monotonic()-start})
     finally:observer_api.close(ph)
    if current!=last:timeline.append({'elapsed':time.monotonic()-start,'members':current});last=current
    if not bound.is_set() and (procout/'owned-process.json').is_file():
     owner=load(procout/'owned-process.json');key=(owner['pid'],owner['creation_filetime']);assert owner['job_name']==request['job_name'] and owner['runtime_fingerprint']==manifest['runtime_fingerprint']
     if key in identities:
      assert not gaps and identities[key]['executable_file']['sha256']==manifest['executable']['sha256'];actual=observer_api.limits(h);assert actual['memory_bytes']==spec['memory_bytes'] and actual['maximum_processes']==32
      ack={'kind':'windows_compiler_observer_ready','job_name':request['job_name'],'runtime_fingerprint':manifest['runtime_fingerprint'],'main_pid':owner['pid'],'main_creation_filetime':owner['creation_filetime']}
      temporary=OUT/'observer-ready.pending.json';temporary.write_text(json.dumps(ack)+'\n',encoding='utf-8');temporary.rename(OUT/'observer-ready.json');bound.set()
   stop.wait(.01)
 except BaseException as error:
  gaps.append({'operation':'observer','reason':str(error)});write('observer-refusal.json',{'reason':str(error),'compiler_must_not_start_without_ack':True})
 finally:
  if h:observer_api.close(h)
(OUT/'producer.txt').write_bytes(Path(__file__).read_bytes());write('scope.json',{'kind':'owned_single_compile_diagnostic','native_tests':0,'model_runs':0,'full_build_acceptance':False,'scientific_worker_admitted':False,'A2_reclassified':False,'A2_remaining_pid_identity':'unknown','parent_process_identity_not_claimed':True,'discrete_snapshot_scope':True})
try:
 api_gate=load(BASE/'jobs/windows-job-drain-api-a2/terminal.json');assert api_gate['passed'] and api_gate['executed_tests']==26 and not api_gate['skipped']
 assert subprocess.check_output(['git','-C',str(TOOLS),'rev-parse','HEAD'],text=True).strip()==spec['tools_root'];assert package_fingerprint()=='4d166c7fd5d299b50ae649693def6dc0fc160e984eba17e582d388b0d07d7ae9';write('tools-source.json',{'head':spec['tools_root'],'path':str(TOOLS),'package_fingerprint':package_fingerprint(),'separate_compiler_source_root':str(SOURCE)})
 source=source_closure(SOURCE);assert source['root']['head']==spec['root'] and source['Libraries/Nmsdk-PulseLib']['head']==spec['pulse'] and len(source)==8;write('source-before.json',source)
 prior=load(BASE/'jobs/windows-composite-service-build-a2/build-process/result.json');assert prior['execution']=='descendants_remaining' and prior['all_processes_closed'] is True;write('A2-kernel-closure.json',job_state(prior['job_name']));assert not job_state(prior['job_name'])['pids']
 status=api.Memory();status.length=C.sizeof(status);api.check(api.memory_status(C.byref(status)));assert status.available_physical>=spec['minimum_available_physical_bytes'];write('host-memory.json',{'available_physical_bytes':int(status.available_physical),'memory_limit_bytes':spec['memory_bytes'],'launch_reserve_bytes':2*1024**3})
 for name in ('runtime-fixture-identity-windows-a2','runtime-a6','runtime-windows-assigned-sdk-a1','runtime-windows-composite-service-a2'):frozen[name]=inventory(BASE/name);write(name+'-before.json',frozen[name])
 cache=cache_records();write('cache-before.json',cache);original=Path(spec['original_object']['path']);assert record(original)=={k:spec['original_object'][k] for k in ('bytes','sha256')};write('object-preimage.json',{'path':str(original),**record(original)})
 diagnostic=OUT/'diagnostic';diagnostic.mkdir();assert Path(spec['output']).resolve()==diagnostic.resolve();args=spec['derived_arguments'];changes=[{'index':i,'before':a,'after':b} for i,(a,b) in enumerate(zip(spec['original_arguments'],args)) if a!=b];assert changes==spec['argument_changes'] and len(changes)==2
 assert args[60]=='/Fo'+str(diagnostic).replace('\\','/')+'/NativeCompositeTrainingEvidence.cpp.obj' and args[61]=='/Fd'+str(diagnostic).replace('\\','/')+'/NativeCompositeTrainingEvidence.pdb'
 waiter=OUT/'wait-for-observer.py';waiter.write_text("from pathlib import Path\nimport json,sys,time\np=Path(sys.argv[1]);end=time.monotonic()+30\nwhile time.monotonic()<end:\n if (p/'observer-refusal.json').exists():raise SystemExit(17)\n if (p/'observer-ready.json').is_file():\n  a=json.loads((p/'observer-ready.json').read_text(encoding='utf-8'));r=json.loads((p/'compiler-process/request.json').read_text(encoding='utf-8'));o=json.loads((p/'compiler-process/owned-process.json').read_text(encoding='utf-8'));assert a['kind']=='windows_compiler_observer_ready' and a['job_name']==r['job_name']==o['job_name'] and a['runtime_fingerprint']==r['runtime']['runtime_fingerprint'] and a['main_pid']==o['pid'] and a['main_creation_filetime']==o['creation_filetime'];raise SystemExit(0)\n time.sleep(.01)\nraise SystemExit(18)\n",encoding='utf-8',newline='\n')
 vs=Path('C:/Program Files/Microsoft Visual Studio/18/Community');vcvars=vs/'VC/Auxiliary/Build/vcvars64.bat';vsdev=vs/'Common7/Tools/VsDevCmd.bat';assert sha(vsdev)=='a7815e85d636828e5cf70fe4235b11fcb41750896a4d2d60756b43bacaf4f0b2'
 compiler=Path(args[0]);assert compiler.is_file();batch=OUT/'compile.cmd';lines=['@echo off','setlocal',subprocess.list2cmdline([sys.executable,'-B','-X','utf8',str(waiter),str(OUT)]),'if errorlevel 1 exit /b 17','set "VSCMD_SKIP_SENDTELEMETRY=1"','call '+subprocess.list2cmdline([str(vcvars)])+' > '+subprocess.list2cmdline([str(OUT/'vcvars.log')])+' 2>&1','if errorlevel 1 exit /b 11',subprocess.list2cmdline(args),'if errorlevel 1 exit /b 13','exit /b 0'];batch.write_text('\r\n'.join(lines)+'\r\n',encoding='ascii',newline='')
 backend=file_record(TOOLS/'Scripts/StructTrain/TimeLearner/windows_process.py');manifest={'schema_version':2,'windows_source_root':str(SOURCE),'source_closure':source,'executable':file_record(Path(os.environ['COMSPEC'])),'app_ini':file_record(batch),'compiler':file_record(compiler),'resolved_libraries':[],'loaded_process_files':None,'windows_backend':backend,'build_flags':{'role':'owned_actual_single_compile_diagnostic_not_full_build','windows_backend_sha256':backend['sha256'],'VSCMD_SKIP_SENDTELEMETRY':'1','observer_barrier_before_toolchain':True,'spec_sha256':sha(SPEC),'tools_source_root':spec['tools_root'],'owned_job_drain_seconds':spec['owned_job_drain_seconds']},'loader_environment':{k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}};manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write('runtime.json',manifest);write('commands.json',spec)
 observer=threading.Thread(target=observe,daemon=True);observer.start();result=execute(manifest,['/d','/c',str(batch)],BUILD,OUT/'compiler-process',memory_bytes=spec['memory_bytes'],maximum_processes=32,maximum_wall_seconds=900,lock_file=BASE/'locks/worker.lock',owned_job_drain_seconds=spec['owned_job_drain_seconds']);write('compiler-result.json',result)
 assert bound.is_set(),'observer_not_bound_compiler_not_admitted';obj=diagnostic/'NativeCompositeTrainingEvidence.cpp.obj';assert obj.is_file() and obj.stat().st_size>0,'actual_new_object_missing';write('actual-object.json',{'path':str(obj),**record(obj),'actual_compile_output':True,'full_build_acceptance':False})
 assert result['validity']=='valid' and result['returncode']==0 and result['all_processes_closed'],result
 assert job_state(result['job_name'])['pids']==[];write('kernel-closure.json',job_state(result['job_name']))
 if spec['owned_job_drain_seconds']==0:assert result['execution'] in ('completed','descendants_remaining'),result
 else:assert result['execution']=='completed' and result['owned_job_drain']['natural_empty'] is True,result
 passed=True
except BaseException as error:write('exception.json',{'reason':str(error),'traceback':traceback.format_exc()})
finally:
 stop.set()
 if observer:observer.join(10)
 write('owned-process-identities.json',{'bound_before_toolchain':bound.is_set(),'identities':list(identities.values()),'timeline':timeline,'gaps':gaps,'scope':'only sampled owned Job members; no global enumeration; not complete spawn history'})
 guards={}
 toolhead=subprocess.check_output(['git','-C',str(TOOLS),'rev-parse','HEAD'],text=True).strip();toolstatus=subprocess.check_output(['git','-C',str(TOOLS),'status','--porcelain','--untracked-files=no'],text=True).strip();toolafter={'head':toolhead,'package_fingerprint':package_fingerprint(),'clean':not toolstatus};write('tools-after.json',toolafter);guards['tools_source']=toolafter=={'head':spec['tools_root'],'package_fingerprint':'4d166c7fd5d299b50ae649693def6dc0fc160e984eba17e582d388b0d07d7ae9','clean':True}
 for name,before in frozen.items():after=inventory(BASE/name);write(name+'-after.json',after);guards[name]=before==after
 if cache:write('cache-after.json',cache_records());guards['cache']=cache==cache_records()
 if original is not None:guards['original_object']=record(original)=={k:spec['original_object'][k] for k in ('bytes','sha256')}
 if source is not None:after=source_closure(SOURCE);write('source-after.json',after);guards['source']=source==after
 write('terminal.json',{'passed':passed and all(guards.values()),'diagnostic_only':True,'observer_bound':bound.is_set(),'identity_gap_count':len(gaps),'whole_spawn_history_claimed':False,'signed_owned_job_drain_seconds':spec['owned_job_drain_seconds'],'backend_execution':None if result is None else result['execution'],'guards':guards,'actual_native_tests':0,'actual_model_runs':0,'full_build_accepted':False,'scientific_worker_admitted':False,'A2_reclassified':False,'A2_remaining_pid_identity':'unknown'});print('FINISHED',passed and all(guards.values()),flush=True)
raise SystemExit(0 if passed and all(guards.values()) else 1)
