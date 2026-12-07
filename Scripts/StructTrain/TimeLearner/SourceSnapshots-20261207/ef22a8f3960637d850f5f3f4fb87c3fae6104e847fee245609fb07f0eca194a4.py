from pathlib import Path
import ctypes as C,hashlib,json,os,subprocess,sys,traceback
try:
 b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-physical-threshold-DATA3-sdk43-win-dg21'
 sys.path.insert(0,str(source));sys.dont_write_bytecode=True
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 def git(repo,*args,data=None):
  return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],
   input=data,stderr=subprocess.PIPE,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW,
   env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0'))
 root='891a75b39b2b020025aedc7e6158f89fd2f25ed2';assert git(source,'rev-parse','HEAD').decode().strip()==root
 original=b/'jobs/windows-physical-threshold-DATA3-sdk43-build-dg21';old=json.loads((original/'specification.json').read_bytes())
 terminal=json.loads((original/'terminal.json').read_bytes());result=json.loads((original/'build-result.json').read_bytes())
 assert terminal['build_accepted'] is False and result['returncode']==0 and result['validity']=='valid'
 assert result['execution']=='descendants_remaining' and result['all_processes_closed']
 runtime=Path(old['runtime_root']);profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
 import importlib.util
 descriptor=importlib.util.spec_from_file_location('count_closed_build_kernel',profile/'audit-closed-build.py')
 checks=importlib.util.module_from_spec(descriptor);descriptor.loader.exec_module(checks)
 kernel=checks.verify_original_kernel(json.loads((original/'build-process/owned-process.json').read_bytes()))
 names=('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe')
 targets={n:file_record(runtime/n) for n in names};assert all(v['size']>0 for v in targets.values())
 original_records={p.relative_to(original).as_posix():file_record(p)['sha256'] for p in original.rglob('*') if p.is_file()}
 name='windows-DATA3-sdk43-closed-build-audit-dh11';controls=b/'controls/DATA3-sdk43-closed-build-audit-win-dh11'
 output=b/'jobs'/name;assert not controls.exists() and not output.exists();controls.mkdir()
 spec=dict(kind='timelearner_closed_windows_build_audit',schema_version=1,source_root=str(source),
  original_build_output=str(original),runtime_root=str(runtime),installed_dependencies=old['installed_dependencies'],output_root=str(output),
  source_commit=root,namespace_git_blob=old['namespace_git_blob'],expected_source_files=5180,
  worker_sha256=file_record(profile/'audit-closed-build.py')['sha256'],original_records=original_records,
  expected_targets={n:targets[n]['sha256'] for n in names})
 raw=(json.dumps(spec,indent=2,allow_nan=False)+'\n').encode();(controls/'specification.json').write_bytes(raw)
 (controls/'prepare.py').write_bytes(Path(__file__).read_bytes());(controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
 git(controls,'init','-q');git(controls,'config','user.name','TimeLearner Agent');git(controls,'config','user.email','timelearner@local')
 git(controls,'add','-f','.');git(controls,'commit','-qm','Audit closed DATA3 SDK43 artifacts while preserving original build rejection')
 blob=git(source,'hash-object','-w','--stdin',data=raw).decode().strip()
 assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
 receipt=dict(prepared=True,started=False,attempt=name,source=str(source),source_commit=root,controls=str(controls),
  controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),specification_blob=blob,expected_cpp_tests=43,
  original_build_accepted=False,original_execution=result['execution'],original_returncode=0,kernel=kernel,targets=targets,
  scientific_worker_admitted=False,scientific_verdict=None)
 (controls/'prepared.json').write_bytes((json.dumps(receipt,indent=2)+'\n').encode())
 command=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(profile/'launch-sdk-build.ps1'),
  '-ToolRoot',str(source),'-ToolCommit',root,'-SpecificationBlob',blob,'-Attempt',name,'-WorkerName','audit-closed-build.py']
 p=subprocess.run(command,capture_output=True,timeout=60,creationflags=subprocess.CREATE_NO_WINDOW)
 if p.returncode:raise RuntimeError('audit_dispatch_failed:'+p.stderr.decode('utf-8',errors='replace')[-1200:])
 dispatch=json.loads(p.stdout.decode('utf-8-sig'));receipt.update(started=True,dispatch=dispatch)
 print(json.dumps(receipt))
except BaseException as error:print(json.dumps(dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None)))
