from tl_remote_api_20261130 import *
j='M40-published-temporal-report-cache-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=r'''from pathlib import Path
import datetime,hashlib,html,json,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor']);arc=Path(q['archive']);data=Path(q['data']);target=data/q['cache_relative'];sys.path.insert(0,str(A));os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False);f.write(chr(10))
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and not target.exists();assert load(data/'data.root.json')['storage_id']==q['storage_id']and hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()==q['archive_marker_sha256'];assert target.resolve(strict=False).is_relative_to((data/'cache/timelearner').resolve())and shutil.disk_usage(data).free>32*1024**3+q['maximum_cache_bytes'];assert shutil.disk_usage(B).free>16*1024**3+8*1024**2
main=Reservations.open_existing(B/'resource-reservations.sqlite3');volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');first=second=None;stop=threading.Event();errors=[];thread=None;before=_source_snapshot(A,q['actor_commit']);started=time.monotonic();O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
try:
 first=main.reserve(q['job_id'],coalesce_resource_requests([dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]]),ttl_seconds=600,demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=8*1024**2));second=volume.reserve(q['job_id']+'-Data2',[dict(path=str(target),access='write')],ttl_seconds=600,demands=dict(disk_bytes=q['maximum_cache_bytes']));target.mkdir(parents=True,exist_ok=False);lock=threading.Lock()
 def guard():
  if errors:raise RuntimeError('cache_watchdog_failed:'+repr(errors))
  assert not(C/'cancel.request').exists()and time.monotonic()-started<18000 and shutil.disk_usage(B).free>16*1024**3 and shutil.disk_usage(data).free>32*1024**3 and _allocated_output_bytes(target)<=q['maximum_cache_bytes']and _allocated_output_bytes(O)<=8*1024**2
  with lock:main.heartbeat(first['token'],ttl_seconds=600);volume.heartbeat(second['token'],ttl_seconds=600)
 def watch():
  while not stop.wait(10):
   try:guard()
   except BaseException as e:errors.append(repr(e));write(O/'watchdog-failure.json',dict(reason=repr(e),traceback=traceback.format_exc()));import _thread;_thread.interrupt_main();return
 thread=threading.Thread(target=watch,daemon=True);thread.start();sources={};total=0
 for role,item in q['reports'].items():
  catalogue=arc/item['catalogue'];reader=arc/item['reader'];cr=file_record(catalogue);rr=file_record(reader);assert cr['sha256']==item['catalogue_sha256']and rr['sha256']==item['reader_sha256'];cat=load(catalogue);proof=load(reader);assert proof['archive_members_verified']==cat['members']and proof['source_catalogue']['sha256']==cr['sha256'];total+=cat['expanded_bytes'];assert total<=q['maximum_cache_bytes']-16*1024**2;folder=target/role;folder.mkdir();packet=folder/'packet';packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);restoration=restore_native_bundle(packet/'bundle.json',folder/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==cat['members'];sources[role]=dict(catalogue=cr,reader=rr,restoration=restoration,index=(folder/'restored/report/index.html').relative_to(target).as_posix());guard()
 sections=['<!doctype html><meta charset="utf-8"><title>TimeLearner: опубликованные временные реакции</title><style>body{font:18px system-ui;margin:28px;max-width:1200px}li{margin:8px}table{border-collapse:collapse}td,th{border:1px solid #bbb;padding:8px}</style><h1>TimeLearner: временные реакции сохранённых моделей</h1><p>Кэш восстановлен из проверенного внешнего архива. Модели повторно не рассчитывались. Счётчики распознавания не заменяют проверку времени выходного события и сходимости обучения.</p><ul>']
 for role,title in [('rs-reset-stream','Classic, настройка сопротивлений: 32 реакции со сбросом и без'),('ns-33conditions','Classic, настройка числа синапсов: 283 реакции в 33 условиях')]:sections.append('<li><a href="'+sources[role]['index']+'">'+html.escape(title)+'</a></li>')
 sections.append('</ul><h2>Положительная часть сигнала LT и детали: Classic/Rs</h2><p>Полные отрицательные фазы сохранены в исходных обзорах. Эти отдельные масштабы позволяют видеть положительные волны около порога; отсчёты и события не изменены.</p><ul>')
 root=target/'rs-reset-stream/restored/report'
 for meta in sorted(root.glob('LT-*.json')):
  report=load(meta);assert report['all_declared_trials_rendered']and report['all_observations_complete']
  for trial in report['trials']:
   links=[]
   for view in trial['views']:
    if view['view']=='overview'or view['view'].startswith('positive-lobe-detail'):
     name=next(x for x in view['files']if x.endswith('.png'));p=root/meta.stem/trial['folder']/name;assert p.is_file();from urllib.parse import quote;links.append('<a href="'+quote(p.relative_to(target).as_posix(),safe='/')+'">'+html.escape(view['view'])+'</a>')
   sections.append('<li>'+html.escape(meta.stem+' · '+trial['sample_id'])+': '+' · '.join(links)+'</li>')
 sections.append('</ul><p>Полная визуальная приёмка всех рисунков ещё не завершена. Первичные результаты и все исходные контрольные суммы находятся в авторитетном архиве M40; этот каталог является воспроизводимым кэшем.</p>');(target/'index.html').write_text(''.join(sections),'utf8')
 from html.parser import HTMLParser
 from urllib.parse import urlsplit,unquote
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[]
  def handle_starttag(self,tag,attrs):
   for key,value in attrs:
    if key in ['href','src']and value:self.links.append(value)
 checked=0
 for p in target.rglob('*.html'):
  parser=Links();parser.feed(p.read_text('utf8'))
  for raw in parser.links:
   link=urlsplit(raw)
   if link.scheme or link.netloc or not link.path:continue
   result=(p.parent/unquote(link.path)).resolve(strict=True);assert result.is_relative_to(target.resolve());checked+=1
 guard();assert _source_snapshot(A,q['actor_commit'])==before
 for item in sources.values():assert file_record(Path(item['catalogue']['path']))==item['catalogue']and file_record(Path(item['reader']['path']))==item['reader']
 receipt=dict(kind='timelearner_published_temporal_report_shared_cache',schema_version=1,storage_id=q['storage_id'],cache_relative=q['cache_relative'],sources=sources,restored_members=sum(x['restoration']['archive_members_verified']for x in sources.values()),expanded_primary_bytes=total,allocated_cache_bytes=_allocated_output_bytes(target),maximum_cache_bytes=q['maximum_cache_bytes'],HTML_local_links_verified=checked,index=file_record(target/'index.html'),full_visual_acceptance_complete=False,authoritative_archive_unchanged=True,new_native_calls=0,scientific_verdict=None);write(target/'retention.json',receipt);write(O/'cache-result.json',receipt);pointer=dict(kind=receipt['kind'],schema_version=1,storage_id=q['storage_id'],cache_relative=q['cache_relative'],index_relative=q['cache_relative']+'/index.html',index_sha256=receipt['index']['sha256'],retention=store(target/'retention.json',arc),source_catalogues={role:x['catalogue']for role,x in sources.items()},cache_is_reproducible=True,new_native_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(pointer,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);time.sleep(2);record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest();write(O/'terminal.json',dict(execution='completed',catalogue=record,cache=receipt,new_native_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
except BaseException as e:write(O/'failure.json',dict(type=type(e).__name__,reason=repr(e),traceback=traceback.format_exc(),no_Native_retry=True));raise
finally:
 stop.set()
 if thread is not None:thread.join(15)
 if second is not None:volume.release(second['token'],note='Published plots cache restored and verified; canonical archive unchanged.')
 if first is not None:main.release(first['token'],note='Only published figures restored; no model calculation or redrawing.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,unit='timelearner-'+j,base='/media/user/Data/TimeLearnerRefactor',actor='/media/user/Data/TimeLearnerRefactor/operators/fourth-reset-78a95aff-20261130',actor_commit='78a95aff906d1099d9a02edab8f8a414a4e2a53c',archive='/media/user/Data/Nmsdk-StructTrainExpArchive',archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',data='/mnt/disk2tb/Nmsdk-StructTrainExpData',storage_id='53aa6baa-14da-4688-b16c-7bbd52b8dae3',cache_relative='cache/timelearner/PublishedTemporalReports-20261130',maximum_cache_bytes=1024**3,reports={role:dict(catalogue='experiments/2026-11-30/'+cat+'.json',catalogue_sha256=sha,reader='experiments/2026-11-30/'+reader+'.json',reader_sha256=rsha)for role,cat,sha,reader,rsha in [('rs-reset-stream','ClassicRs-short-matched-reset-pairs-Soma-LT-report4-20261130','041f4103d0829ed78da54332f575de70858304715a6416d6113d1efb1c9594dd','ClassicRs-short-matched-reset-Soma-LT-report-archive-reader4-20261130','11e715e6a9a92ef006bf075c4d752c575dcb8d1d6b713a3880d7f6ae8aca294f'),('ns-33conditions','Win8-all33-temporal-report-source-links-fixed4-20261130','4c77da743655e3ead90c3bde252d03699badd820bfdf41920c4f1e337eb7437e','Win8-all33-fixed-temporal-report-independent-reader4-20261130','3b01504b8ca8d8b41e16f7b40d74b62ece02df4c24a5dd2752c8ed04c74bd02b')]},worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('17',q['base'],j,D,memory=3*1024**3,wall=19000))
