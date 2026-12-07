from pathlib import Path
import json,os,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1])
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
api,k=_kernel()
def write(p,v):
    with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
    request=json.loads((c/'request.json').read_bytes());prior=b/'controls/heldout-report-isolated-dm5'
    begun=time.monotonic();write(c/'waiting.json',dict(waiting_for=str(prior),maximum_wait_seconds=14400))
    while True:
        owner=prior/'owner.json'
        closed=owner.exists() and not live(api,k,json.loads(owner.read_bytes()))
        processes=list(prior.rglob('owned-process.json'))
        closed=closed and processes and all(not live(api,k,json.loads(p.read_bytes()))for p in processes)
        if closed and (prior/'exception.json').exists():raise RuntimeError('upstream_heldout_plot_failed')
        if closed and (prior/'terminal.json').exists():break
        assert time.monotonic()-begun<14400,'upstream_report_not_closed_within_wait'
        time.sleep(20)
    runtime=json.loads((prior/'runtime.json').read_bytes())
    runtime['build_flags']=dict(runtime['build_flags'],role='archive_finished_heldout_cache_and_preserve_failed_preparation')
    runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
    write(c/'runtime.json',runtime)
    with _environment({name:runtime['loader_environment'].get(name)for name in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')}):
        result=execute(runtime,['-B',str(c/'packer.py'),str(c)],c,c/'pack-process',
                       memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=7200,
                       lock_file=c/'package.lock',cooperative_capture=False)
    write(c/'pack-process-result.json',result)
    assert result['execution']=='completed' and result['returncode']==0 and result['all_processes_closed'],'closed_report_archive_failed'
    write(c/'terminal.json',json.loads((c/'package-result.json').read_bytes()))
except BaseException as error:
    write(c/'exception.json',dict(reason=str(error),traceback=traceback.format_exc(),scientific_verdict=None));raise
