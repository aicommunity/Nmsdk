from pathlib import Path
import os,sys,json,subprocess,shutil
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,S,D=map(Path,[q[k]for k in('base','actor','source_root','data')]);O=B/'readbacks'/q['job_id'];K=D/'cache/timelearner'/q['job_id'];assert not O.exists()and not K.exists();sys.dont_write_bytecode=True;sys.path.insert(0,str(A))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.report_cache import publish
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
assert file_record(C/'worker.py')['sha256']==q['worker_sha256'];P=B/'readbacks'/q['source_job'];terminal=json.loads((P/'terminal.json').read_bytes());assert terminal['validity']=='valid'and terminal['observations']==q['expected_observations'] and terminal['source_model_revision']==q['model_revision'];assert 'MainPID=0' in subprocess.check_output(['systemctl','--user','show','tl-'+q['source_job']+'.service','-p','MainPID'],text=True);assert shutil.disk_usage(B).free>=int(1.5*1024**3)+4*1024**2 and shutil.disk_usage(D).free>=32*1024**3+128*1024**2
O.mkdir();pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');lease=dl=None
try:
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(S,'read'),(P,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=1024**3,disk_bytes=4*1024**2));dl=disk.reserve(q['job_id'],[dict(path=str(K),access='write')],ttl_seconds=1200,demands=dict(disk_bytes=128*1024**2));before=_source_snapshot(A,q['actor_commit']);entries=[p.relative_to(S).as_posix()for p in S.rglob('*')if p.is_file()];indexes=[n for n in entries if n.endswith('index.html')];assert len(indexes)==2
 result=publish(S,K,D,entries=entries,indexes=indexes,maximum_bytes=128*1024**2);assert _source_snapshot(A,q['actor_commit'])==before;write_json_record(O/'terminal.json',dict(execution='completed',validity='valid_link_complete_cache',cache=str(K),receipt=result,source_terminal=file_record(P/'terminal.json'),new_Native_calls=0),output_root=O)
finally:
 if dl:disk.release(dl['token'],note='All cache bytes and link closure checked twice; no rendering or model call.')
 if lease:pool.release(lease['token'],note='Closed cache publication.')
