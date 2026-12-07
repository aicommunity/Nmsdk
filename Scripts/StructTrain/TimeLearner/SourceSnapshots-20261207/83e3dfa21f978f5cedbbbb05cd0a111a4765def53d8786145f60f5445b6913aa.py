from pathlib import Path
import sys,os,json,hashlib,subprocess,datetime,traceback,ctypes,time,shutil,uuid
sys.dont_write_bytecode=True
base=Path('D:/Projects/TimeLearnerWorker');control=base/'controls/windows8-bootstrap-fn8';transfer=base/'transfers/windows-runtime-subset-fn8';sdk=base/'source-cyclic-selection-sdk237-win-fc13';actor=base/'source-fourth-history-actor-fn8';root_commit='4f5e48721eea80b18bd009b9dbe4ce011be7ae90'
log=(control/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def write(path,value):
 with path.open('x',encoding='utf-8',newline='\n')as stream:json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
def progress(stage,**values):
 row=dict(stage=stage,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**values);pending=control/('progress.'+uuid.uuid4().hex+'.pending');write(pending,row);os.replace(pending,control/'progress.json');print(json.dumps(row),flush=True)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
gitexe=Path('C:/Program Files/Git/cmd/git.exe');assert gitexe.is_file()
def git(where,*arguments,input_bytes=None):
 cmd=[str(gitexe),'-c','maintenance.auto=false','-c','gc.auto=0','--no-optional-locks','-C',str(where),*arguments];begin=time.monotonic();env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never');r=subprocess.run(cmd,input=input_bytes,capture_output=True,timeout=1500,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
 row=dict(arguments=cmd,returncode=r.returncode,wall_seconds=time.monotonic()-begin,stdout=r.stdout.decode('utf-8',errors='replace'),stderr=r.stderr.decode('utf-8',errors='replace'))
 with(control/'git-commands.jsonl').open('a',encoding='utf-8',newline='\n')as f:f.write(json.dumps(row,ensure_ascii=False)+'\n')
 assert r.returncode==0,row;return r.stdout.decode('utf-8').strip()
def checkout(where,head,url,patterns,label):
 assert where.is_relative_to(base)and not(where/'.git').exists()
 if where.exists():assert where.is_dir()and not any(where.iterdir()),str(where)
 else:where.mkdir(parents=True)
 progress('git_init',repository=label,head=head);git(where,'init');git(where,'config','core.autocrlf','false');git(where,'config','core.eol','lf');git(where,'config','core.longpaths','true');git(where,'remote','add','origin',url)
 progress('git_fetch',repository=label,head=head);git(where,'fetch','--filter=blob:none','--depth','1','--no-tags','origin',head);git(where,'sparse-checkout','init','--no-cone');git(where,'sparse-checkout','set','--no-cone','--stdin',input_bytes=('\n'.join(patterns)+'\n').encode('utf-8'));git(where,'checkout','--detach',head);assert git(where,'rev-parse','HEAD')==head;assert not git(where,'status','--porcelain','--untracked-files=all','--ignore-submodules=all');progress('git_checked_out',repository=label,head=head)
try:
 assert base.resolve()==Path('D:/Projects/TimeLearnerWorker').resolve()and not base.is_symlink()and shutil.disk_usage(base).free>10*1024**3
 k=ctypes.WinDLL('kernel32',use_last_error=True);k.GetCurrentProcess.restype=ctypes.c_void_p;k.GetProcessTimes.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_ulonglong)]*4;times=[ctypes.c_ulonglong()for _ in range(4)];assert k.GetProcessTimes(k.GetCurrentProcess(),*[ctypes.byref(v)for v in times]);write(control/'owner.json',dict(pid=os.getpid(),creation_filetime=str(times[0].value),task='TimeLearner-Windows8-bootstrap-fn8',host=os.environ['COMPUTERNAME']))
 assert sha(transfer/'origin-inventory.json')=='6c86637929ef4798e8bf59f548c283175c47a206865a68054e3395c1cc03a1b1'
 inventory=json.loads((transfer/'origin-inventory.json').read_bytes());assert len(inventory['source_namespace'])==5221 and len(inventory['repositories'])==8
 for r in sorted(inventory['repositories'],key=lambda x:(x['relative']!='root',x['relative'])):
  checkout(sdk if r['relative']=='root'else sdk/r['relative'],r['head'],r['url'],r['sparse_paths'],r['relative'])
 progress('verify_exact_source_namespace');actual={}
 for directory,dirs,names in os.walk(sdk):
  dirs[:]=[d for d in dirs if d!='.git']
  for n in names:
   if n=='.git':continue
   f=Path(directory)/n;assert not f.is_symlink();actual[f.relative_to(sdk).as_posix()]=dict(bytes=f.stat().st_size,sha256=sha(f))
 assert actual==inventory['source_namespace'],dict(missing=sorted(set(inventory['source_namespace'])-set(actual)),unexpected=sorted(set(actual)-set(inventory['source_namespace'])),changed=[n for n in set(actual)&set(inventory['source_namespace'])if actual[n]!=inventory['source_namespace'][n]])
 write(control/'source-namespace-verification.json',dict(files=len(actual),all_bytes_equal_origin=True,new_build_performed=False))
 checkout(actor,root_commit,'https://github.com/aicommunity/Nmsdk.git',['/.gitmodules','/.gitattributes','/.gitignore','/AGENTS.md','/Scripts/'],'python_actor')
 sys.path.insert(0,str(actor))
 from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
 from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
 from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
 assert source_closure(sdk)==inventory['origin_source_closure']
 for name,expected in {'bundle.json':(8635,'1fd676c9b137f225ea7dd174256fbb0055e5217791b335fe42dfb1a0a9bba928'),'primary.tar.xz':(11869584,'672c1ae5bc92dd82e84c57abeafad18c3a873fb4b6f10b52e43f370e65f80326')}.items():assert (transfer/name).stat().st_size==expected[0]and sha(transfer/name)==expected[1]
 restored=transfer/'restored';progress('restore_54_member_execution_subset');restoration=restore_native_bundle(transfer/'bundle.json',restored);assert restoration['archive_members_verified']==54;write(control/'portable-restoration.json',restoration)
 runtime=base/'runtime-cyclic-selection-sdk237-win-fc13';runtime.mkdir(exist_ok=False)
 for n in inventory['included_runtime_files']:
  src=restored/'runtime'/n;expected=inventory['runtime_inventory'][n];assert src.stat().st_size==expected['bytes']and sha(src)==expected['sha256'];dest=runtime/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
 assert len(inventory['included_runtime_files'])==50
 original=json.loads((restored/'origin-runtime.json').read_bytes());manifest=json.loads((restored/'origin-runtime.json').read_bytes());origin_ini=Path(original['app_ini']['path']).name;ini=runtime/origin_ini;before=ini.read_bytes();old='C:/Projects/TimeLearnerWorker/source-cyclic-selection-sdk237-win-fc13/Bin/';new=sdk.as_posix()+'/Bin/';assert before.count(old.encode())==4;ini.write_bytes(before.replace(old.encode(),new.encode()))
 compiler=base/'transfers/compiler-origin-fn8/cl.exe';compiler.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(restored/'compiler-origin/cl.exe',compiler);assert sha(compiler)==original['compiler']['sha256']
 manifest['executable']=file_record(runtime/Path(original['executable']['path']).name);manifest['app_ini']=file_record(ini);manifest['compiler']=file_record(compiler);manifest['resolved_libraries']=[file_record(runtime/Path(x['path']).relative_to(Path(original['executable']['path']).parent))for x in original['resolved_libraries']]
 assert original['loaded_process_files']is None;manifest['loaded_process_files']=None;manifest['loader_environment']={x:os.environ.get(x)for x in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')};manifest['windows_source_root']=str(sdk);manifest['windows_backend']=file_record(actor/'Scripts/StructTrain/TimeLearner/windows_process.py');manifest['build_flags']['windows_backend_sha256']=manifest['windows_backend']['sha256'];manifest['build_flags']['python_tool_root']=root_commit;manifest['build_flags']['NMSDK_DEPLOY_ROOT']=runtime.as_posix();manifest['build_flags']['NMSDK_RESOURCE_ROOT']=(sdk/'Bin').as_posix();manifest['build_flags']['role']='imported_Windows8_native_runtime_admission';manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);verify_runtime(manifest)
 write(control/'runtime.json',manifest);write(control/'import-provenance.json',dict(origin_host='Ryzen7-5825U',origin_runtime_fingerprint=original['runtime_fingerprint'],origin_executable=original['executable'],origin_compiler=original['compiler'],origin_runtime_manifest_sha256=sha(restored/'origin-runtime.json'),source_namespace_files=5221,source_namespace_identical=True,compiled_runtime_files_copied=50,only_deployed_ini_changed=True,deployed_ini_original_sha256=original['app_ini']['sha256'],deployed_ini_sha256=manifest['app_ini']['sha256'],D_drive_requested_by_user=True,compiler_executed=False,new_build_performed=False,actual_loaded_library_capture_pending=True,model_replay_pending=True,scientific_verdict=None))
 progress('inspect_owned_native_CLI')
 from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
 cli=inspect_native_cli(manifest,['preflight','physical-model-export','physical-model-evaluate'],require_file_source=True,evidence_output=control/'cli');write(control/'cli.json',cli)
 assert source_closure(sdk)==inventory['origin_source_closure']
 for n,expected in actual.items():
  f=sdk/n;assert f.stat().st_size==expected['bytes']and sha(f)==expected['sha256']
 write(control/'terminal.json',dict(kind='timelearner_Windows8_D_drive_bootstrap',schema_version=1,execution='completed',source_closure_verified=True,source_namespace_files_verified=5221,portable_members_verified=54,runtime_files_deployed=50,runtime_fingerprint=manifest['runtime_fingerprint'],native_CLI_passed=True,checked_file_source_advertised=True,new_build_performed=False,scientific_experiments_started=False,model_replay_pending=True,worker_scientifically_admitted=False,python_actor_root=root_commit,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));progress('bootstrap_completed_model_replay_pending')
except BaseException as e:
 write(control/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat()));traceback.print_exc();raise