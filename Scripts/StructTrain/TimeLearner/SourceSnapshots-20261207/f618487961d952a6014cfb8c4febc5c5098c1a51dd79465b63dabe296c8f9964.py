from tl_remote_api_20261130 import *
j='Ns-Gen-rejected-basin-waveforms-analysis4-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path,PurePosixPath
import csv,datetime,gc,hashlib,html,json,math,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);sys.path[:0]=[q['matplotlib_libs'],str(A)];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
assert file_record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists();source=Path('/mnt/disk4tb/TimeLearnerRefactor/readbacks');assert shutil.disk_usage(B).free>=24*1024**3;pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(source,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=4*1024**3,disk_bytes=512*1024**2));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);stop=threading.Event();errors=[];begun=time.monotonic();volume_lease=None

def guard():
 assert not errors and time.monotonic()-begun<10000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=512*1024**2;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 from Scripts.StructTrain.TimeLearner.plotting import plotting_runtime
 write(O/'plotting-runtime.json',plotting_runtime());(O/'figures').mkdir();sections=[];results=[];files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'};bound={}
 for name in q['source_jobs']:
  N=source/name/'train/native';execution=load(N/'execution.json');assert execution['sha256']==canonical_model_sha256({k:v for k,v in execution.items()if k!='sha256'});artifacts={r['path']:r for r in execution['artifacts']};summary=load(N/'train_stopped_summary.json');h=summary['historical_summary'];rejected={r['trial_id']:r for r in h['rejections']};assert summary['sha256']==canonical_model_sha256({k:v for k,v in summary.items()if k!='sha256'});source_records={}
  def verify(rel):
   assert type(rel)is str and not PurePosixPath(rel).is_absolute()and '..'not in PurePosixPath(rel).parts and rel in artifacts;p=N.joinpath(*PurePosixPath(rel).parts);r=file_record(p);assert r['size']==artifacts[rel]['bytes']and r['sha256']==artifacts[rel]['sha256'];source_records[rel]=r;files['native/'+name+'/'+rel]=p;bound[str(p)]=r;return p
  for rel in ['train_stopped_summary.json','job.json','composite-measurements/index.json']:verify(rel)
  bound[str(N/'execution.json')]=file_record(N/'execution.json');files['native/'+name+'/execution.json']=N/'execution.json';case=[]
  for gp in sorted((N/'composite-measurements').glob('group-*.json')):
   g=load(gp);trial=g['logical_request']['trial_id']
   if trial not in rejected:continue
   verify(gp.relative_to(N).as_posix());native=g['native_group'];entry=dict(source_job=name,group=source_records[gp.relative_to(N).as_posix()],logical_request=g['logical_request'],rejection=rejected[trial],group_state=g['group_state'],complete_group=g['complete_group'],selection=g['selection'],measurement=g['measurement'],raw_trials_complete=len(g['raw_trials']),frame_csvs=[],figure=None,classification_not_recalculated=True)
   if native is None:entry['plot_unavailable_reason']='no_native_group';case.append(entry);continue
   traces=[]
   for packet in g['raw_trials']:
    ref=packet['primary_ref'];path=verify(ref['relative_path']);assert file_record(path)['sha256']==ref['sha256']and path.stat().st_size==ref['bytes'];role=path.stem;channel=g['method_specification']['channel'];column='soma'+str(channel)
    with path.open(newline='')as f:
     reader=csv.DictReader(f);assert reader.fieldnames==['time','stimulus']+['soma'+str(i)for i in range(len(native['specification']['physical_channel_paths']))];rows=[{k:float(v)for k,v in row.items()}for row in reader]
    assert rows and all(math.isfinite(v)for row in rows for v in row.values());times=[r['time']-rows[0]['time']for r in rows];assert all(a<b for a,b in zip(times,times[1:]));traces.append(dict(role=role,time=times,values=[r[column]for r in rows],stimulus=[r['stimulus']for r in rows],stimuli=packet['actual_stimuli'],origin=rows[0]['time']));entry['frame_csvs'].append(dict(role=role,record=file_record(path),samples=len(rows),channel=column))
   full=next((v for v in traces if v['role']=='full-before'),None)
   if full is None:entry['plot_unavailable_reason']='full-before_not_recorded';case.append(entry);continue
   fig,axes=plt.subplots(3,1,figsize=(18,11),sharex=True);axes[0].plot(full['time'],full['values'],label='Full burst: native Soma'+str(g['method_specification']['channel']+1),lw=1.8);repeat=next((v for v in traces if v['role']=='full-after'),None)
   if repeat:axes[0].plot(repeat['time'],repeat['values'],'--',label='Repeated full burst',lw=1)
   twin=axes[0].twinx();twin.plot(full['time'],full['stimulus'],color='#f2922b',alpha=.55,lw=.7,label='Recorded generator');twin.set_ylim(-.05,1.2);twin.set_ylabel('Native input');axes[0].legend(loc='upper right');geometry=g['selection'].get('geometry')if type(g['selection'])is dict else None
   if geometry:
    for candidate in geometry['candidates']:
     m=candidate['maximum'];x=m['time']-full['origin'];axes[0].scatter([x],[m['raw_potential']],s=24);axes[0].annotate(candidate['status']+'; necessary='+str(candidate['necessary_inputs']),(x,m['raw_potential']),xytext=(3,8),textcoords='offset points',fontsize=8,rotation=12)
   for trace in traces:
    if not trace['role'].startswith('omit-'):continue
    axes[1].plot(trace['time'],trace['values'],label=trace['role'],lw=1.2)
    if len(trace['time'])==len(full['time'])and max(abs(a-b)for a,b in zip(trace['time'],full['time']))<1e-9:axes[2].plot(full['time'],[a-b for a,b in zip(full['values'],trace['values'])],label='Full minus '+trace['role'],lw=1.2)
   for ax in axes:
    ax.grid(alpha=.25);ax.set_ylabel('Native soma units');ax.set_xlim(0,1.8)
    for stimulus in full['stimuli']:ax.axvline(stimulus['time']-full['origin'],color='#f2922b',alpha=.35,lw=.8)
   axes[0].set_title('Full response and repeated response');axes[1].set_title('Recorded responses with one source impulse omitted');axes[2].set_title('Counterfactual differences; these are diagnostic curves, not separate impulse responses');axes[1].legend(ncol=4);axes[2].legend(ncol=4);axes[2].set_xlabel('Time from native trial start [s]');fig.suptitle(name+' | '+trial.split('/session/1/')[-1]+' | '+rejected[trial]['reason']+'\nAssigned impulse '+str(native['specification']['assigned_input'])+'; no criterion or tolerance changed',fontsize=12);fig.tight_layout(rect=(0,0,1,.94));image=O/'figures'/(name+'-'+gp.stem+'.png');fig.savefig(image,dpi=150);plt.close(fig);entry['figure']=file_record(image);entry['native_assignment']=native['assignment'];case.append(entry);sections.append('<section><h2>'+html.escape(name+' '+trial)+'</h2><p>'+html.escape(rejected[trial]['reason'])+'</p><div class="canvas"><img loading="lazy" src="figures/'+html.escape(image.name)+'"></div></section>');guard();del g;gc.collect()
  assert len(case)==len(rejected),'every_rejection_must_be_located_in_primary_groups';results.append(dict(source_job=name,source_Train_outcome=execution['training_outcome'],model_revision=execution['model_revision'],rejections=case,source_records=source_records))
 write(O/'result.json',dict(cases=results,new_native_model_calls=0,source_audits_reused=True,new_peak_assignment_decision=False,all_recorded_rejections_located=True,scientific_verdict=None));(O/'index.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Ns Gen rejected measurements</title><style>body{font:16px system-ui;margin:24px}.canvas{overflow-x:auto}img{max-width:none}section{border-top:1px solid #ccc}</style><h1>Ns Gen: recorded rejected measurements</h1><p>Native Soma output and actual impulses. Original assignment and Train outcomes are preserved. Omission differences alone do not identify an isolated impulse response.</p>'+''.join(sections),'utf8');guard();assert all(file_record(Path(p))==r for p,r in bound.items());assert _source_snapshot(A,q['actor_commit'])==before
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';cache=data/'cache/timelearner'/q['job_id'];assert not cache.exists();volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');volume_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=600,demands=dict(disk_bytes=128*1024**2));shutil.copytree(O/'figures',cache/'figures');shutil.copyfile(O/'index.html',cache/'index.html');shutil.copyfile(O/'result.json',cache/'result.json');files['derived/result.json']=O/'result.json';files['derived/index.html']=O/'index.html';files['derived/plotting-runtime.json']=O/'plotting-runtime.json'
 for p in(O/'figures').iterdir():files['derived/figures/'+p.name]=p
 bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((archive/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';primary=store(O/'bundle/primary.tar.xz',archive);reference=store(O/'bundle/bundle.json',archive);receipt=dict(kind='timelearner_Ns_Gen_rejected_basin_waveform_exhibits',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],source_jobs=q['source_jobs'],rejections=sum(len(x['rejections'])for x in results),figures=len(sections),source_complete_Train_packages_not_duplicated=True,new_native_model_calls=0,original_classifications_unchanged=True,independent_restore_pending=True,scientific_verdict=None);friendly=archive/'experiments/2026-11-30/Ns-Gen-rejected-basin-waveforms-20261130.json';write(friendly,receipt);write(O/'terminal.json',dict(execution='completed',receipt=receipt,catalogue=file_record(friendly),cache=str(cache),all_original_source_files_unchanged=True,visual_review_pending=True,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()));volume.release(volume_lease['token'],note='Closed derived waveform cache; primary remains in canonical archive.');volume_lease=None
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),original_sources_retained=True,new_native_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Closed native waveform analysis; no new model calls.');
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_Ns_Gen_rejected_waveform_study',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',matplotlib_libs='/home/user/Nmsdk-experiments/readbacks/Plotting-environment-worker4-20261130/site-packages',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),source_jobs=['stockgen-ns-classic-m40-20261130','stockgen-ns-branch-m40-20261130'],new_native_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=4*1024**3,wall=10800))
