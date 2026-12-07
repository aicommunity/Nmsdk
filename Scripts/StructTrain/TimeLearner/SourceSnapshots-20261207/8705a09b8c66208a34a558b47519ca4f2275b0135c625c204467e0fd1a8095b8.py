from pathlib import Path
import csv,datetime,gc,hashlib,json,math,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path[:0]=[q['matplotlib_libs'],str(A)];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(arc)
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();before=_source_snapshot(A,q['actor_commit']);pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(A,'read'),(C,'read'),(arc,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));stop=threading.Event();errors=[];begun=time.monotonic();volume_lease=None

def guard():
 assert not errors and time.monotonic()-begun<10000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 catalogues={};restorations={};files={'producer/request.json':C/'request.json','producer/worker.py':C/'worker.py'}
 for role,relative in q['catalogues'].items():
  p=arc/relative;catalogues[role]=file_record(p);cat=load(p);packet=O/(role+'-packet');packet.mkdir();shutil.copyfile(resolve(cat['bundle'],arc),packet/'bundle.json');write(packet/'primary.tar.xz.archive.json',cat['primary']);restorations[role]=restore_native_bundle(packet/'bundle.json',O/role,compatibility=RETAIN_ALIASES);assert restorations[role]['archive_members_verified']==cat['members'];files['sources/'+role+'-catalogue.json']=p
 figures=O/'figures';figures.mkdir();results=[];refusals=[];figure_names=[]
 for topology,prefix in [('classic','source-0'),('branch','source-2')]:
  traces={};cases=[]
  for ns in [1,2,4,8,16,32]:
   name=topology+'-Ns'+str(ns);root=O/'lower'/topology/name if ns<=8 else O/'upper'/prefix/name;N=root/'native';job=load(N/'job.json');audit=audit_execution('probe',N,job);assert audit['primary_evidence_checked']and audit['model_unchanged']and audit['observation_complete']and audit['execution']=='completed'and audit['training_started']is False;write(O/(name+'-audit.json'),audit);files['audits/'+name+'.json']=O/(name+'-audit.json');p=N/'probe_trial_1.csv'
   with p.open(newline='')as f:reader=csv.DictReader(f);columns=reader.fieldnames;rows=[{k:float(v)for k,v in r.items()}for r in reader]
   assert len(rows)==3601 and columns[:2]==['time','stimulus']and all(math.isfinite(v)for row in rows for v in row.values());traces[ns]=(columns,rows);maxima={}
   for ch in columns[2:]:
    values=[r[ch]for r in rows];m=max(values);maxima[ch]=dict(maximum=m,time=rows[values.index(m)]['time'],strict_local_maxima=[dict(time=rows[i]['time'],value=values[i])for i in range(1,len(values)-1)if values[i]>values[i-1]and values[i]>=values[i+1]and values[i]>max(1e-8,m*.01)])
   cases.append(dict(Ns=ns,original_observation_valid=audit['observation_valid'],original_observation_reasons=load(N/'probe_trial_1.json')['observation']['reasons'],diagnostic_global_maxima=maxima,raw_csv=file_record(p),full_native_audit=file_record(O/(name+'-audit.json'))));files['primary/'+topology+'/'+name+'.csv']=p
   fig,axes=plt.subplots(len(columns)-1,1,figsize=(16,3.2*(len(columns)-1)),sharex=True,squeeze=False);axes=axes[:,0]
   for ax,ch in zip(axes,columns[2:]):
    ax.plot([r['time']for r in rows],[r[ch]for r in rows],color='#185ca8',lw=1.5);ax.set_ylabel('native units; SI unverified');ax.set_title(ch);ax.grid(True,alpha=.25)
   axes[-1].step([r['time']for r in rows],[r['stimulus']for r in rows],where='post',color='#dd7917');axes[-1].set_ylabel('actual generator');axes[-1].set_xlabel('Native absolute time [s]');axes[-1].set_xlim(0,1.8);fig.suptitle(topology.title()+'; fixed fresh geometry; Ns='+str(ns)+'\nComplete recorded burst; original assigned-impulse validity retained',fontsize=14);fig.tight_layout(rect=(0,0,1,.95));stem=topology+'-Ns'+str(ns);fig.savefig(figures/(stem+'.png'),dpi=150);fig.savefig(figures/(stem+'.svg'));plt.close(fig);figure_names.append(stem+'.png');guard()
  columns=traces[1][0];fig,axes=plt.subplots(len(columns)-1,1,figsize=(16,3.2*(len(columns)-1)),sharex=True,squeeze=False);axes=axes[:,0]
  for ax,ch in zip(axes,columns[2:]):
   for ns,(names,rows)in traces.items():
    values=[r[ch]for r in rows];maximum=max(values);ax.plot([r['time']for r in rows],[v/maximum if maximum else 0 for v in values],label='Ns='+str(ns),lw=1.5)
   ax.set_title(ch+'; each curve / its own positive maximum');ax.set_ylabel('relative amplitude');ax.legend(ncol=6);ax.grid(True,alpha=.25)
  rows=traces[1][1];axes[-1].step([r['time']for r in rows],[r['stimulus']for r in rows],where='post',color='#dd7917');axes[-1].set_ylabel('actual generator');axes[-1].set_xlabel('Native absolute time [s]');axes[-1].set_xlim(0,1.8);fig.suptitle(topology.title()+'; Ns=1,2,4,8,16,32 at the same fresh geometry\nAmplitude-normalized shape comparison; not an assigned-impulse certificate',fontsize=14);fig.tight_layout(rect=(0,0,1,.95));stem=topology+'-one-to32-normalized';fig.savefig(figures/(stem+'.png'),dpi=150);fig.savefig(figures/(stem+'.svg'));plt.close(fig);figure_names.append(stem+'.png');results.append(dict(topology=topology,cases=cases))
  root=O/'upper'/prefix/(topology+'-Ns64');manifest=load(root/'run-manifest.json');stderr=(root/'process/stderr.log').read_text();assert manifest['execution']=='process_error'and manifest['validity']=='unverified_execution'and'channel_step_not_certified_strictly_stable'in stderr and not(root/'native/probe_trial_1.json').exists();refusals.append(dict(topology=topology,Ns=64,original_execution=manifest['execution'],original_validity=manifest['validity'],reason='channel_step_not_certified_strictly_stable',no_measured_response=True,not_PhysicalInfeasible=True));gc.collect()
 assert _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=results,refusals=refusals,restorations=restorations,source_catalogues=catalogues,fresh_graph_differs_from_original_rejected_Train=True,assigned_impulse_validity_not_replaced_by_global_maximum=True,new_native_model_calls=0,scientific_verdict=None));files['analysis/result.json']=O/'result.json'
 for p in figures.iterdir():files['analysis/figures/'+p.name]=p
 html='<!doctype html><meta charset="utf-8"><title>Ns1–32 fixed geometry</title><style>body{font:17px system-ui;margin:24px}img{width:2400px;max-width:none}.plot{overflow-x:auto}</style><h1>Native fixed-geometry bursts, Ns=1–32</h1><p>Full time windows and actual inputs. Fresh graph is not an exact historical model replay. Global peaks do not replace assigned-impulse validity. Ns64 refused before observation; Ns128 not tested.</p>'+''.join('<h2>'+n+'</h2><div class="plot"><img src="figures/'+n+'"></div>'for n in figure_names);(O/'index.html').write_text(html,'utf8');files['analysis/index.html']=O/'index.html';bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_fixed_geometry_Ns1_to32_independent_native_data_analysis',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=bundle['expanded_bytes'],native_probe_audits=12,Native_refusals=2,source_catalogues=catalogues,figures=14,new_native_model_calls=0,visual_QA_pending=True,scientific_verdict=None);catalogue=arc/'experiments/2026-11-30/Gen-Ns1-to32-independent-analysis4-20261130.json';write(catalogue,receipt)
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']==q['data_storage_id'];cache=data/'cache/timelearner'/q['job_id'];volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');volume_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=600,demands=dict(disk_bytes=96*1024**2));cache.mkdir();shutil.copytree(figures,cache/'figures');shutil.copyfile(O/'index.html',cache/'index.html');shutil.copyfile(O/'result.json',cache/'result.json');assert _allocated_output_bytes(cache)<96*1024**2;write(O/'terminal.json',dict(execution='completed',native_probe_audits=12,Native_refusals=2,cache=str(cache),catalogue=file_record(catalogue),receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()));volume.release(volume_lease['token'],note='Closed derived plots; original bundles retained.');volume_lease=None
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),new_native_model_calls=0,no_Native_retry=True));raise
finally:
 stop.set();thread.join(15)
 if volume_lease is not None:volume.release(volume_lease['token'],note='Derived cache operation closed after failure; primaries retained.')
 pool.release(lease['token'],note='Closed data-only Ns mechanism analysis; no Native calls.')
