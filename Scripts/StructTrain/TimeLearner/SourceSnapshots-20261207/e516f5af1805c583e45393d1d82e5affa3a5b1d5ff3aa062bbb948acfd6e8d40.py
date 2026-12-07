from pathlib import Path
import hashlib,importlib.util,json,os,shutil,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
observer=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(observer)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,observer);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();load=lambda p:json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=load(c/'request.json');source=b/'jobs'/request['source_job'];prior=b/'controls/classic-third-pulse-sensitivity-dn32';assert not live(api,k,load(prior/'owner.json'))and all(not live(api,k,load(p))for p in source.rglob('owned-process.json'))
 assert load(source/'terminal.json')['validity']=='valid'and load(source/'terminal.json')['complete_observations']==8
 assert file_record(c/'plot_algorithm_trials.py')['sha256']==request['renderer_sha256'];assert not(c/'cache').exists()and shutil.disk_usage(b).free>4*1024**3
 runtime=load(b/'controls/heldout-report-isolated-dm5/runtime.json');runtime['build_flags']=dict(runtime['build_flags'],role='Russian_Classic_third_pulse_actual_reaction_figures');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
 last=[0.]
 def monitor(state):
  if time.monotonic()-last[0]<10:return
  last[0]=time.monotonic();assert shutil.disk_usage(b).free>2*1024**3
  out=c/'cache';assert sum(p.stat().st_size for p in out.rglob('*')if p.is_file())<request['maximum_output_bytes']
 with _environment(dict(**{n:runtime['loader_environment'].get(n)for n in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')},MPLCONFIGDIR=str(c/'mpl-config'),MPLBACKEND='Agg',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')):
  result=execute(runtime,['-B',str(c/'render.py'),str(c)],c,c/'render-process',memory_bytes=request['maximum_memory_bytes'],maximum_processes=16,maximum_wall_seconds=request['maximum_wall_seconds'],lock_file=c/'render.lock',cooperative_capture=False,monitor=monitor)
 write(c/'render-process-result.json',result);assert result['execution']=='completed'and result['returncode']==0 and result['all_processes_closed'],'third_pulse_figure_worker_failed'
 write(c/'terminal.json',dict(report=load(c/'report-result.json'),all_render_processes_closed=True,native_model_not_rerun=True,visual_acceptance_complete=False,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
