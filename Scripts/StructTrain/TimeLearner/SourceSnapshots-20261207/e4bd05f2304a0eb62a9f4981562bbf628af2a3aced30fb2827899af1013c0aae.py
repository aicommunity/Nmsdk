from pathlib import Path
import os,subprocess,json,ast
T=Path(os.environ['TEMP']);x=json.loads(json.loads((T/'tl-data4-model-pair-candidates-20261206.json').read_bytes())['stdout'])
pairs=[[a.removeprefix('TimeLearnerRefactor/readbacks/'),b.removeprefix('TimeLearnerRefactor/readbacks/')]for a,b,n in x['size_candidates']]
S=r"""
from pathlib import Path
import sys,subprocess,json
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-dedup-5a23f0963627-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/dedup-model-pairs-a1';R=B/'readbacks'
O.mkdir();J=R/'storage-dedup-model-pairs-20261206-a1';J.mkdir()
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.contained_process import start
from Scripts.StructTrain.TimeLearner.runtime import file_record,resolved_libraries,runtime_content_identity,digest_json
worker=O/'worker.py'
code='''from pathlib import Path
import sys,os,threading,subprocess,json,time,traceback
B=Path('/media/user/Data/TimeLearnerRefactor');A=B/'operators/data4-dedup-5a23f0963627-20261206';O=B/'maintenance/Data4Consolidation-20261206-a1/dedup-model-pairs-a1';R=B/'readbacks';J=R/'storage-dedup-model-pairs-20261206-a1'
sys.path.insert(0,str(A));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.immutable_data_dedup import make_plan,apply_plan
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
reg=Reservations.open_existing(B/'resource-reservations.sqlite3')
lease=reg.reserve('M40-Data4-closed-model-pairs-dedup-20261206-a1',[dict(path=str(R),access='write'),dict(path=str(O),access='write'),dict(path=str(A),access='read')],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=512*1024**2,disk_bytes=128*1024**2))
stop=threading.Event()
def beat():
 while not stop.wait(10):reg.heartbeat(lease['token'],ttl_seconds=1200)
t=threading.Thread(target=beat,daemon=True);t.start()
results=[];skipped=[];pairs=PAIRS
def no_native_or_external_readback_controller():
 active=[]
 for p in Path('/proc').glob('[0-9]*'):
  try:
   if p.stat().st_uid!=os.getuid() or int(p.name)==os.getpid():continue
   comm=(p/'comm').read_text().strip();cmd=(p/'cmdline').read_bytes().replace(b'\\0',b' ').decode(errors='replace');cwd=str((p/'cwd').resolve(strict=True))
   if comm.startswith(('NeuroModeler','Test_PulseLib_')) or (('python'in comm or comm in ('bash','sh')) and (str(R) in cmd or cwd==str(R) or cwd.startswith(str(R)+'/'))):active.append(dict(pid=int(p.name),comm=comm,cwd=cwd))
  except (OSError,ValueError):pass
 if active:raise RuntimeError('active_data_owner:'+repr(active))
 return dict(kind='fresh_same_uid_process_readback',native_or_readback_controllers=active,recorded_unix=time.time(),scope=str(R))
try:
 os.nice(10)
 for i,pair in enumerate(pairs):
  evidence=no_native_or_external_readback_controller()
  try:plan=make_plan(R,[pair],closure_evidence=evidence)
  except ValueError as e:
   if str(e)=='dedup_bytes_differ':skipped.append(dict(pair=pair,reason=str(e)));continue
   raise
  write_json_record(J/(str(i)+'-plan.json'),plan,output_root=J)
  result=apply_plan(plan,reg,lease['token'],J/(str(i)+'-journal.jsonl'));results.append(result)
  progress=dict(kind='Data4_closed_model_pairs_dedup_progress',pairs_considered=i+1,candidate_pairs=len(pairs),pairs_shared=len(results),nonidentical_pairs=len(skipped),allocated_bytes_reclaimed=sum(r['allocated_bytes_reclaimed']for r in results),all_original_names_preserved=True)
  tmp=O/'progress.pending';tmp.write_text(json.dumps(progress));tmp.replace(O/'progress.json')
 result=dict(kind='Data4_closed_model_pairs_dedup_result',results=results,skipped=skipped,all_original_names_preserved=True,all_shared_files_readonly=True,allocated_bytes_reclaimed=sum(r['allocated_bytes_reclaimed']for r in results),scientific_verdict=None)
 write_json_record(O/'result.json',result,output_root=O)
 print(json.dumps({k:v for k,v in result.items()if k not in ('results','skipped')}),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),pairs_shared=len(results),partial_journals=str(J),sources_not_rolled_back=True),output_root=O)
 raise
finally:stop.set();t.join(15);reg.release(lease['token'],note='Owned immutable historical model sharing stopped; per-pair journals retain all original names')
'''.replace('PAIRS',repr(PAIR_VALUES))
compile(code,str(worker),'exec');worker.write_text(code,encoding='utf8')
runtime=dict(schema_version=2,source_closure=dict(kind='Data4_closed_model_dedup',commit='5a23f096362721PLACEHOLDER'),executable=file_record(Path(sys.executable)),app_ini=file_record(worker),compiler=file_record(Path(sys.executable)),resolved_libraries=resolved_libraries(Path(sys.executable)),loaded_process_files=None,loader_environment={},build_flags=dict(role='immutable-historical-model-dedup',native_experiments=False))
runtime['source_closure']['commit']=subprocess.check_output(['git','-C',str(A),'rev-parse','HEAD'],text=True).strip()
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
binding=start(runtime,['-B',str(worker)],str(A),O/'contained',memory_bytes=512*1024**2,tasks=32,maximum_wall_seconds=86400)
print(json.dumps(dict(output=str(O),candidate_pairs=len(PAIR_VALUES),binding=binding)))
""".replace('PAIR_VALUES',repr(pairs))
compile(S,'bootstrap','exec')
p=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-J','user@10.245.1.12','user@10.245.1.17','python3 -B -'],input=S,capture_output=True,text=True,timeout=60)
(T/'tl-Data4-model-pair-dedup-launch-20261206.json').write_text(json.dumps(dict(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),encoding='utf8')
print(p.returncode,p.stdout[-1800:],p.stderr[-1800:])
