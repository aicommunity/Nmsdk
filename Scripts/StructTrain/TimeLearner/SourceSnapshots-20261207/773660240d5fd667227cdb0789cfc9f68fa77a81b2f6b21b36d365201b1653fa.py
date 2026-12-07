from pathlib import Path
import gzip,hashlib,io,json,os,subprocess,sys,traceback,unittest
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());source=Path(q['source']);sdk=Path(q['sdk']);base=Path(q['worker_root']);sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.windows_process import execute
import Scripts.StructTrain.TimeLearner.windows_process as backend
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel
out=Path(q['output']);out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,z):p.write_bytes((json.dumps(z,indent=2,allow_nan=False)+'\n').encode())
try:
 api,k=_kernel();write(out/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())));before=_source_snapshot(source,q['source_commit']);closure=source_closure(sdk);write(out/'source-before.json',before);write(out/'SDK-before.json',closure)
 os.environ['TIMELEARNER_WORKER_METADATA_ROOT']=str(base);stream=io.StringIO();suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in q['tests']);result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);(out/'unit-tests.log').write_text(stream.getvalue(),encoding='utf-8');write(out/'unit-tests.json',dict(declared=q['tests'],tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped)));assert result.testsRun==len(q['tests'])==16 and result.wasSuccessful()and not result.skipped
 profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026';ps_output=out/'git-preparation';batch=out/'metadata.cmd';args=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(profile/'test-git-preparation.ps1'),'-OutputDirectory',str(ps_output),'-SdkRoot',str(sdk),'-SdkCommit',q['sdk_commit'],'-SdkNamespaceBlob',q['namespace_git_blob'],'-ExpectedSdkFiles',str(q['expected_sdk_files'])];batch.write_text('@echo off\r\n'+subprocess.list2cmdline(args)+'\r\nexit /b %errorlevel%\r\n',encoding='ascii',newline='')
 back=file_record(Path(backend.__file__));manifest=dict(schema_version=2,windows_source_root=str(sdk),source_closure=closure,executable=file_record(Path(os.environ['COMSPEC'])),app_ini=file_record(batch),compiler=q['compiler'],resolved_libraries=[],loaded_process_files=None,windows_backend=back,build_flags=dict(role='private_git_preparation_metadata_checks',ASan=False,windows_backend_sha256=back['sha256']),loader_environment={key:os.environ.get(key)for key in['PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']});manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity']);write(out/'metadata-runtime.json',manifest)
 # Metadata uses its own output/lock and only reads the SDK; it can coexist
 # with the separately bounded dependency build or frozen native suite.
 native=execute(manifest,['/d','/c',str(batch)],base,out/'metadata-process',memory_bytes=512*1024**2,maximum_processes=16,maximum_wall_seconds=900,lock_file=base/'locks/workspace-metadata-fr826.lock');write(out/'metadata-process-result.json',native);assert native['execution']=='completed'and native['validity']=='valid'and native['all_processes_closed']
 proof=json.loads((ps_output/'result.json').read_bytes());assert proof['status']=='passed'and proof['executed']>=11;assert _source_snapshot(source,q['source_commit'])==before and source_closure(sdk)==closure;write(out/'source-after.json',before)
 write(out/'terminal.json',dict(execution='completed',validity='valid',worker_root=str(base),source_commit=q['source_commit'],Python_checks=16,PowerShell_checks=proof['executed'],actual_sdk_files=q['expected_sdk_files'],actual_sdk_repositories=8,all_previous_runtime_and_SDK_sources_unchanged=True,new_cpp_or_scientific_model_run=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
