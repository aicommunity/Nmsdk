from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,control_dispatch
s=r'''from pathlib import Path
import json,hashlib,subprocess
O=Path('/home/user/Nmsdk-experiments/readbacks/Worker4-BranchRs-Preinh-independent16-gallery32-20261203-r1')
term=json.loads((O/'terminal.json').read_bytes());state=subprocess.check_output(['systemctl','--user','show','tl-'+O.name,'-p','MainPID','-p','ActiveState'],text=True);assert term['execution']=='completed'and'MainPID=0\n'in state
def rec(p):
 b=p.read_bytes();return dict(path=str(p),size=len(b),sha256=hashlib.sha256(b).hexdigest())
print(json.dumps(dict(output=str(O),terminal=term,closed_unit=state,source_record=rec(O/'report/prepared/sources.json'),source= json.loads((O/'report/prepared/sources.json').read_bytes()),reader=rec(O/'independent-reader.json'))))
'''
proof=remote('BranchRs-Preinh-wrong-label-closed-source','4',s)
(T/'tl-BranchRs-Preinh-wrong-label-closed-source-20261203.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
job='Worker4-BranchRs-Preinh-correct-labels32-20261203-r1';D=T/(job+'-controls');D.mkdir()
w=r'''from pathlib import Path
import os,sys,json,shutil,time,traceback,threading,hashlib
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B,A,D=map(Path,(q['base'],q['actor'],q['data']));O=B/'readbacks'/q['job_id'];P=O/'report';cache=D/'cache/timelearner'/q['job_id'];O.mkdir();log=(O/'worker.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log;sys.path[:0]=[str(A),q['plotting_site']];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import render
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store_data2,resolve,_data_root
pool=disk=lease=dl=thread=None;stop=threading.Event();errors=[];begun=time.monotonic()
def req(v,r):
 if not v:raise ValueError(r)
def write(p,v):return write_json_record(p,v,output_root=O)
try:
 req(file_record(C/'worker.py')['sha256']==q['worker_sha256'],'label_worker_changed');before=_source_snapshot(A,q['actor_commit']);req(_data_root(D)==D,'label_data_root_changed');req(shutil.disk_usage(B).free>=34*1024**3 and shutil.disk_usage(D).free>=34*1024**3,'label_disk_admission')
 pool=Reservations.open_existing(B/'resource-reservations.sqlite3');disk=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3')
 old=Path(q['source_record']['path']);source=old.parent
 lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=1200,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=2*1024**3));dl=disk.reserve(q['job_id'],[dict(path=str(p),access='write')for p in(cache,D/'archive')],ttl_seconds=1200,demands=dict(disk_bytes=2*1024**3))
 write(O/'reservations.json',dict(main=lease,shared=dl));write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
 def guard():
  req(not errors and time.monotonic()-begun<7200 and not(C/'cancel.request').exists(),'label_cancel_wall_or_monitor');req(shutil.disk_usage(B).free>=32*1024**3 and _allocated_output_bytes(O)<=2*1024**3,'label_local_disk');req(shutil.disk_usage(D).free>=32*1024**3,'label_shared_disk');pool.heartbeat(lease['token'],ttl_seconds=1200);disk.heartbeat(dl['token'],ttl_seconds=1200)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:
    errors.append(repr(e));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();req(file_record(old)==q['source_record'],'label_original_sources_changed');original=json.loads(old.read_bytes());req(len(original['trials'])==16,'label_exact16')
 P.mkdir();prepared=P/'prepared';shutil.copytree(source,prepared,ignore=shutil.ignore_patterns('sources.json'));updated=json.loads(json.dumps(original));proof=[]
 for row,previous in zip(updated['trials'],original['trials']):
  req(row['case_id']in('branch-rs-preinh2-5-both-baseline','branch-rs-preinh2-5-both-test'),'label_actual_case_identity');prefix='Branch · Rs · Gen · SegEI';req(row['title'].startswith(prefix)and row['title'].count(prefix)==1,'label_exact_old_prefix');row['title']=row['title'].replace(prefix,'Branch · Rs · Preinh2,5 · NextSeg + SegEI',1)
  req({k:v for k,v in row.items()if k!='title'}=={k:v for k,v in previous.items()if k!='title'},'label_scientific_field_changed');f=row['observation'];a=file_record(source/f['path']);b=file_record(prepared/f['path']);req((a['size'],a['sha256'])==(f['bytes'],f['sha256'])==(b['size'],b['sha256']),'label_observation_bytes_changed');proof.append(dict(id=row['id'],old_title=previous['title'],new_title=row['title'],observation=b))
 write(prepared/'sources.json',updated);write(O/'label-correction.json',dict(source=q['source_record'],changes=proof,only_title_changed=True,new_Native_calls=0,new_Train=False,old_incorrect_gallery_preserved=q['source_output']))
 thresholds={row['case_id']:100. for row in updated['trials']}
 for channel in('soma','lt_potential'):
  result=render(prepared/'sources.json',P/channel,matplotlib_libs=q['plotting_site'],channel_source=channel,decision_thresholds=thresholds if channel=='lt_potential'else None);req(len(result['figures'])==16,'label_figure_count');guard()
 (P/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Branch Rs PSI2,5 Both</title><h1>Branch: Rs, PSI2,5, NextSeg и SegEI</h1><p>Исправлено обозначение физического профиля и торможения в заголовках32 наборов Soma/LT. Все16 наблюдений, модель, порог100 и метрики сохранены: Test0 TP,0 FP,1 FN,7 TN; NonSeparable. Нового обучения или расчёта модели не было. Предыдущий ошибочно подписанный кэш сохранён.</p><a href="soma/index.html">Участки сомы</a><a href="lt_potential/index.html">Сигнал решения LT</a></html>','utf8');shutil.copytree(P,cache)
 expected={p.relative_to(P).as_posix():file_record(p)for p in P.rglob('*')if p.is_file()};previous=None;stable=None
 for attempt in range(6):
  guard();req(set(expected)=={p.relative_to(cache).as_posix()for p in cache.rglob('*')if p.is_file()},'label_cache_namespace')
  actual={n:file_record(cache/n)for n in expected};req(all((r['size'],r['sha256'])==(actual[n]['size'],actual[n]['sha256'])for n,r in expected.items()),'label_cache_bytes')
  if previous==actual:stable=actual;break
  previous=actual;time.sleep(2)
 req(stable is not None,'label_two_stable_reads');write(O/'cache-files.json',dict(files=stable));write(O/'cache-readback.json',dict(files=len(stable),bytes=sum(r['size']for r in stable.values()),two_complete_stable_readbacks=True));req(file_record(old)==q['source_record']and _source_snapshot(A,q['actor_commit'])==before,'label_source_changed_after')
 files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'}
 for p in O.glob('*.json'):files['reader/'+p.name]=p
 create_native_bundle(files,O/'metadata-primary',dictionary_bytes=8*1024**2,deduplicate_content=True);objects={n:store_data2(O/'metadata-primary'/n,D)for n in('bundle.json','primary.tar.xz')}
 for ref in objects.values():resolve(ref,data_root=D)
 write(O/'terminal.json',dict(execution='completed',validity='valid_corrected_labels',source_independent_reader=q['source_reader'],source_record=q['source_record'],objects=objects,complete_observations=16,figure_sets=32,cache=str(cache),cache_files=len(stable),two_complete_stable_cache_readbacks=True,only_titles_changed=True,new_Native_calls=0,new_Train=False,visual_review_complete=False,scientific_verdict=None))
except BaseException as e:
 write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=15)
 if dl is not None:disk.release(dl['token'],note='corrected condition labels only')
 if lease is not None:pool.release(lease['token'],note='corrected condition labels only')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_bytes(w.encode())
q=dict(kind='timelearner_closed_gallery_condition_label_correction',schema_version=1,job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor='/home/user/Nmsdk-experiments/operators/signal-zoom-4b1b84a8240a-20261203',actor_commit='4b1b84a8240a7e34e957d667ffe9c6d14d9a10ce',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',plotting_site='/home/user/Nmsdk-tools/plot-runtime-fr4/venv/lib/python3.10/site-packages',source_record=proof['source_record'],source_output=proof['output'],source_reader=proof['reader'],worker_sha256=hashlib.sha256(w.encode()).hexdigest(),defect='New archive-case adapter inherited Gen/SegEI title for the real Branch/Rs/Preinh2.5/Both source; source observations and metrics are correct.',verification='Only title changes; all16 original observation SHA and other row fields preserved; exact32 sets and two stable cache reads; selected image checked afterwards.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');r=control_dispatch('4',q['base'],job,D,memory=8*1024**3,wall=7800)
(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
