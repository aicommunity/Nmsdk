from pathlib import Path
import ctypes,hashlib,json,os,subprocess,sys,time,traceback
sys.dont_write_bytecode=True;seed=Path(__file__).resolve().parent;q=json.loads((seed/'request.json').read_bytes());out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;k.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)];k.CloseHandle.argtypes=[ctypes.c_void_p]
def live(z):
 h=k.OpenProcess(0x1000,False,z['pid']);v=[ctypes.c_ulonglong()for _ in range(4)];e=ctypes.c_ulong();yes=bool(h and k.GetProcessTimes(h,*[ctypes.byref(x)for x in v])and str(v[0].value)==z['creation_filetime']and k.GetExitCodeProcess(h,ctypes.byref(e))and e.value==259)
 if h:k.CloseHandle(h)
 return yes
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def digest(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(label,args,seconds):
 with(out/(label+'-stdout.log')).open('xb')as stdout,(out/(label+'-stderr.log')).open('xb')as stderr:r=subprocess.run([sys.executable,'-B','-X','utf8',*args],stdout=stdout,stderr=stderr,timeout=seconds,creationflags=subprocess.CREATE_NO_WINDOW)
 write(out/(label+'-closed.json'),dict(returncode=r.returncode));assert not r.returncode,label+'_failed'
try:
 v=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(x)for x in v]);write(out/'owner.json',dict(pid=os.getpid(),creation_filetime=str(v[0].value),executable=sys.executable))
 parent=Path(q['build_parent']);started=time.monotonic()
 while not(parent/'owner.json').is_file()or live(load(parent/'owner.json')):assert time.monotonic()-started<14400,'build_wait_expired';time.sleep(15)
 original=Path(q['build_output']);assert(original/'terminal.json').is_file(),'build_did_not_reach_native_terminal';write(out/'original-parent-terminal.json',{n:load(parent/n)for n in ['terminal.json','failure.json']if(parent/n).is_file()})
 c=out/'frozen-controls';c.mkdir()
 for n in ['.gitattributes','worker.py','request.json','dispatch-command.txt']:(c/n).write_bytes((seed/n).read_bytes())
 def git(*a):
  r=subprocess.run(['git','-C',str(c),'-c','gc.auto=0',*a],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
  with(out/'git-commands.jsonl').open('a',encoding='utf-8')as f:f.write(json.dumps(dict(arguments=a,returncode=r.returncode,stderr=r.stderr.decode(errors='replace')))+'\n')
  assert not r.returncode,r.stderr.decode(errors='replace');return r.stdout
 for a in [['init','-b','codex/portable-replay-gate-'+q['attempt']],['config','user.name','TimeLearner worker'],['config','user.email','timelearner@localhost'],['config','gc.auto','0'],['config','maintenance.auto','false'],['add','.'],['commit','-qm','Freeze sequential new-runtime audit and27 native cases including saved DATA and negative transport controls']]:git(*a)
 sdk=Path(q['sdk']);profile=sdk/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026';spec0=load(original/'specification.json');assert spec0['source_commit']==q['source_commit']and spec0['expected_source_files']==5256
 audit=out/'audit';aw=profile/'audit-closed-build.py';spec=dict(kind='timelearner_closed_windows_build_audit',schema_version=spec0['schema_version'],worker_root=q['worker_root'],worker_sha256=digest(aw),source_root=str(sdk),original_build_output=str(original),runtime_root=q['runtime'],installed_dependencies=spec0['installed_dependencies'],output_root=str(audit),source_commit=q['source_commit'],namespace_git_blob=spec0['namespace_git_blob'],expected_source_files=5256,original_records={p.relative_to(original).as_posix():digest(p)for p in original.rglob('*')if p.is_file()},expected_targets={n:digest(Path(q['runtime'])/n)for n in ['NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe']})
 if 'dependency_layout'in spec0:spec['dependency_layout']=spec0['dependency_layout']
 write(c/'audit-specification.json',spec);git('add','audit-specification.json');git('commit','-qm','Freeze closed new SDK audit with original outcome retained');write(out/'audit-controls.json',dict(commit=git('rev-parse','HEAD').decode().strip()));run('audit',[str(aw),'--specification',str(c/'audit-specification.json'),'--worker-root',q['worker_root']],2100);assert load(audit/'terminal.json')['audit_passed']
 nw=profile/'validate-native.py';fixture=Path(q['fixture']);assert fixture.stat().st_size==323020 and digest(fixture)=='d58ce13f3759a9e7c38f65c2cdb3059bb7ddccbd152d7e4144564c1efa36b234';spec=dict(kind='timelearner_windows_native_validation',schema_version=3,worker_root=q['worker_root'],worker_sha256=digest(nw),source_root=str(sdk),source_commit=q['source_commit'],gate_source_root=str(sdk),gate_source_commit=q['source_commit'],runtime_root=q['runtime'],closed_build_audit=str(audit),output_root=str(out/'validation'),cmake_cache=q['cmake_cache'],expected_test_ids=q['test_ids'],maximum_wall_seconds=7200,process_limits=dict(memory_bytes=8*1024**3,maximum_processes=64),audit_records={p.name:digest(p)for p in audit.iterdir()if p.is_file()},data_inputs=[dict(name='classic-package6.qz',path=str(fixture),bytes=323020,sha256=digest(fixture))],artifact_directories={});write(c/'native-specification.json',spec);git('add','native-specification.json');git('commit','-qm','Freeze27 actual C++ cases and exact historical model bytes before native execution');write(out/'native-controls.json',dict(commit=git('rev-parse','HEAD').decode().strip()));run('native',[str(nw),'--specification',str(c/'native-specification.json'),'--worker-root',q['worker_root']],7800)
 result=load(out/'validation/gate-result.json');assert result['assertion_status']=='passed'and result['validity']=='valid'and result['inventory']['observed']==27 and result['data_inputs']['source_bytes_unchanged']and result['data_inputs']['staged_bytes_unchanged']
 for i in range(3):
  v=load(out/f'validation/native-gate/native/actual-class-image-cycle-{i}.json');assert v['schema_version']==3 and v['archive_portable_equal']and v['physical_comparison']['match']
 write(out/'terminal.json',dict(execution='completed',validity='valid',native_cases=27,portable_saved_model_cycles=3,source_commit=q['source_commit'],full_runtime_audit=True,original_DATA_failures_preserved=True,scientific_worker_admitted=False,external_primary_and_independent_reader_pending=True,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
