from pathlib import Path
import sys,os,json,traceback,shutil,subprocess,time
sys.dont_write_bytecode=True;actor=Path('/home/user/Nmsdk');sys.path.insert(0,str(actor));head='109c2ca194ce80df7d3bf8ffa0a156e9d6e29e52'
out=Path('/home/user/Nmsdk-experiments/Branch-followups-independent-fr378');controls=Path('/home/user/Nmsdk-experiments/Branch-followups-independent-controls-fr379')
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.contained_runner import execute
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
try:
 assert shutil.disk_usage('/').free>41*1024**3
 before=_source_snapshot(actor,head);write(out/'source-before.json',before)
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ.get('INVOCATION_ID')))
 runtime=dict(schema_version=2,source_closure=dict(role='Branch_35_closed_followups_independent_reader_and_gallery',operator_root=head),executable=file_record(Path(sys.executable)),app_ini=file_record(controls/'specification.json'),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(worker=file_record(controls/'child.py'),control_commit=subprocess.check_output(['git','-C',str(controls),'rev-parse','HEAD']).decode().strip()))
 runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity']);write(out/'runtime.json',runtime)
 last_check=[0.]
 def monitor(state):
  assert shutil.disk_usage('/').free>=33*1024**3,'jump_root_reserve'
  if time.monotonic()-last_check[0]>10:
   assert sum(p.stat().st_size for p in out.rglob('*')if p.is_file())<8*1024**3,'output_budget'
   last_check[0]=time.monotonic()
 for phase,seconds in [('prepare',3600),('render',7200)]:
  r=execute(runtime,['-B',str(controls/'child.py'),phase],actor,out/(phase+'-process'),seconds,memory_bytes=8*1024**3,tasks=128,cooperative_capture=True,monitor=monitor);write(out/(phase+'-process-result.json'),r)
  assert r['execution']=='completed'and r['returncode']==0 and r['all_processes_closed']and r['runtime_provenance']=='loaded_files_captured'
 assert _source_snapshot(actor,head)==before
 files={p.relative_to(out).as_posix():p for p in out.rglob('*')if p.is_file()and not p.is_symlink()and not any(p.is_relative_to(out/x)for x in ['restored','input-package','source-proof-metadata','mpl-cache','packed'])and p!=out/'worker.log'}
 for p in controls.iterdir():
  if p.is_file():files['controls/'+p.name]=p
 subprocess.run(['git','-C',str(controls),'bundle','create',str(out/'controls.bundle'),'--all'],check=True,capture_output=True);files['controls.bundle']=out/'controls.bundle'
 for phase in ['prepare','render']:
  for r in load(out/(phase+'-process/loaded-files.json')):
   p=Path(r['path']);assert file_record(p)==r;files['actual-reader-loaded-bytes/'+r['sha256']]=p
  for r in load(out/(phase+'-process/python-modules.json')).values():
   p=Path(r['path']);assert file_record(p)==r;files['actual-reader-module-bytes/'+r['sha256']]=p
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 a=load(out/'independent-analysis.json');write(out/'producer-result.json',dict(kind='timelearner_Branch_fixed_model_35_followups_independent_gallery',schema_version=1,source_catalog=load(out/'plan.json')['cases'][0]['source_catalog'],source_members=189,members=len(packed['members']),objects={n:file_record(out/'packed'/n)for n in ['bundle.json','primary.tar.xz']},observations=35,PNG=70,SVG=70,analyses=[{k:v for k,v in x.items()if k not in ['source_records_content_verified','trials']}for x in a['analyses']],all35_native_observations_reaudited=True,all_original_main_native_loaded_bytes_verified=True,all_actual_reader_loaded_bytes_preserved=True,source_eight_recheck=True,all_reader_processes_closed=True,auxiliary_CLI_capture_gap_retained=True,visual_review_complete=False,new_Train=False,new_calibration=False,independent_positive_holdout=False,scientific_verdict=None))
 write(out/'terminal.json',dict(execution='completed',observations=35,PNG=70,SVG=70,members=len(packed['members']),visual_review_complete=False))
except BaseException as e:
 write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
