from pathlib import Path
import hashlib,importlib.util,json,os,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1])
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py'
assert hashlib.sha256(observer.read_bytes()).hexdigest()=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476'
name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';spec=importlib.util.spec_from_file_location(name,observer);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
api,k=_kernel()
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
    for name in ['heldout-report-isolated-dm5','heldout-cache-archive-dm10','dimension-lifecycle-native-dn2','classic-third-pulse-sensitivity-dn7']:
        root=b/'controls'/name;assert not live(api,k,json.loads((root/'owner.json').read_bytes()))
        assert all(not live(api,k,json.loads(p.read_bytes()))for p in root.rglob('owned-process.json'))
    assert not (b/'jobs/native-dimension-lifecycle-closure-dn2').exists()and not(b/'jobs/classic-policy4-third-pulse-eight-dn7').exists()
    runtime=json.loads((b/'controls/heldout-report-isolated-dm5/runtime.json').read_bytes())
    runtime['build_flags']=dict(runtime['build_flags'],role='validate_finished_physical_report_schema_and_archive_without_rerender')
    runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
    with _environment({name:runtime['loader_environment'].get(name)for name in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
        result=execute(runtime,['-B',str(c/'packer.py'),str(c)],c,c/'pack-process',memory_bytes=4*1024**3,
                       maximum_processes=16,maximum_wall_seconds=7200,lock_file=c/'package.lock',cooperative_capture=False)
    write(c/'pack-process-result.json',result)
    assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'physical_cache_revalidation_or_archive_failed'
    write(c/'terminal.json',json.loads((c/'package-result.json').read_bytes()))
except BaseException as error:
    write(c/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
