from pathlib import Path
import json,os,shutil,sys,time,traceback
b=Path('C:/Projects/TimeLearnerWorker');c=Path(sys.argv[1]);s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.windows_process import execute
from Scripts.StructTrain.TimeLearner.native_gate import _environment
api,k=_kernel()
def write(p,v):
 with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
write(c/'owner.json',dict(pid=os.getpid(),**api.identity(k.GetCurrentProcess())))
try:
 request=json.loads((c/'request.json').read_bytes());failed=b/'controls'/request['previous_failed_control'];assert (failed/'exception.json').exists()and not live(api,k,json.loads((failed/'owner.json').read_bytes()))and all(not live(api,k,json.loads(p.read_bytes()))for p in failed.rglob('owned-process.json'));prior=b/'controls/scorer-duration-corrected-dl11';assert not live(api,k,json.loads((prior/'owner.json').read_bytes()))and json.loads((prior/'terminal.json').read_bytes())['python_checks']['successful'];assert all(not live(api,k,json.loads(p.read_bytes()))for p in prior.rglob('owned-process.json'));native=b/'jobs'/request['source_job'];assert json.loads((native/'terminal.json').read_bytes())['complete_observations']==8 and all(not live(api,k,json.loads(p.read_bytes()))for p in native.rglob('owned-process.json'))
 target=b/request['dependency_target'];assert not target.exists()and shutil.disk_usage(b).free>4*1024**3
 runtime=json.loads((b/'controls/classic-policy4-primary-audit-dj4/analysis-runtime.json').read_bytes());runtime['build_flags']=dict(runtime['build_flags'],role='isolated_heldout_plot_dependency_install_and_report');runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(c/'runtime.json',runtime)
 args=['-B',str(c/'installer.py'),str(c)]
 with _environment(dict(**{k:runtime['loader_environment'].get(k)for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')},PIP_CONFIG_FILE=os.devnull,PIP_INDEX_URL=request['package_index'],PIP_EXTRA_INDEX_URL='',PIP_NO_INPUT='1')):
  install=execute(runtime,args,c,c/'install-process',memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800,lock_file=c/'dependency.lock',cooperative_capture=False)
 write(c/'install-result.json',install);assert install['execution']=='completed'and install['returncode']==0 and install['all_processes_closed'],'isolated_plot_dependency_install_failed'
 pip=json.loads((c/'pip-report.json').read_bytes());locked={r['metadata']['name']:dict(version=r['metadata']['version'],source=r['download_info']['url'],sha256=r['download_info']['archive_info']['hashes']['sha256'])for r in pip['install']};write(c/'resolved-packages.json',locked);assert sum(p.stat().st_size for p in target.rglob('*')if p.is_file())<=request['maximum_dependency_bytes']
 last=[0.]
 def monitor(state):
  if time.monotonic()-last[0]<10:return
  last[0]=time.monotonic();assert shutil.disk_usage(b).free>=1024**3,'heldout_report_disk_floor';out=b/request['output'];assert sum(p.stat().st_size for p in out.rglob('*')if p.is_file())<=request['maximum_output_bytes'],'heldout_report_output_budget'
 with _environment(dict(**{k:runtime['loader_environment'].get(k)for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')},MPLCONFIGDIR=str(c/'mpl-config'),MPLBACKEND='Agg',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')):
  report=execute(runtime,['-B',str(c/'render.py'),str(c)],c,c/'render-process',memory_bytes=request['reporting_memory_bytes'],maximum_processes=64,maximum_wall_seconds=request['reporting_wall_seconds'],lock_file=c/'report.lock',cooperative_capture=False,monitor=monitor)
 write(c/'render-process-result.json',report);assert report['execution']=='completed'and report['returncode']==0 and report['all_processes_closed'],'actual_heldout_report_failed';result=json.loads((c/'report-result.json').read_bytes());write(c/'terminal.json',dict(kind='timelearner_isolated_Windows_heldout_report_completed',schema_version=1,report=result,installed_packages=locked,existing_model_runtime_unchanged=True,native_model_not_rerun=True,visual_acceptance_complete=False,scientific_verdict=None))
except BaseException as e:write(c/'exception.json',dict(reason=str(e),traceback=traceback.format_exc(),scientific_verdict=None));raise
