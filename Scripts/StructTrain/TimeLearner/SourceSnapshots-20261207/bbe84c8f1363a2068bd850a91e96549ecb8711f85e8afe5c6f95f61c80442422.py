from tl_remote_api_20261130 import *
j='Gen-Ns-fixed-geometry-eight-probes-analysis4-20261130';D=T/(j+'-controls');D.mkdir()
w=r'''from pathlib import Path
import csv,datetime,gc,hashlib,html,json,math,os,shutil,sys,threading,time,traceback
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());B=Path('/home/user/Nmsdk-experiments');O=B/'readbacks'/q['job_id'];A=Path(q['actor']);S=Path('/mnt/disk4tb/TimeLearnerRefactor');sys.path[:0]=[q['matplotlib_libs'],str(A)];os.environ.update(MPLCONFIGDIR=str(O/'mpl-config'),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def record(p):return dict(file_record(p))
def rows(p):
 with p.open(newline='')as f:
  reader=csv.DictReader(f);names=reader.fieldnames;out=[{k:float(v)for k,v in r.items()}for r in reader]
 assert len(out)==3601 and names[:2]==['time','stimulus']and all(math.isfinite(v)for r in out for v in r.values());return names,out
assert record(C/'worker.py')['sha256']==q['worker_sha256']and not O.exists()and shutil.disk_usage(B).free>=18*1024**3
pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=pool.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(S,'read'),(O,'write')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=3*1024**3,disk_bytes=1024**3));O.mkdir();write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']));before=_source_snapshot(A,q['actor_commit']);begun=time.monotonic();stop=threading.Event();errors=[];volume_lease=None

def guard():assert not errors and time.monotonic()-begun<10000 and not(C/'cancel.request').exists()and shutil.disk_usage(B).free>=16*1024**3 and _allocated_output_bytes(O)<=1024**3;pool.heartbeat(lease['token'],ttl_seconds=600)
def watch():
 while not stop.wait(10):
  try:guard()
  except BaseException as e:errors.append(str(e));import _thread;_thread.interrupt_main();return
thread=threading.Thread(target=watch,daemon=True);thread.start()
try:
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 figures=O/'figures';figures.mkdir();files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json'};results=[];source_records={}
 for topology,job,group_id in [('classic','Gen-Ns-fixed-rejected-geometry-burst-mechanism-M40-20261130','000012'),('branch','Gen-Ns-fixed-Branch-geometry-burst-mechanism-M40-20261130-r2','000024')]:
  R=S/'readbacks'/job;source_group=S/'readbacks'/('stockgen-ns-'+topology+'-m40-20261130')/'train/native/composite-measurements'/('group-'+group_id+'.json');g=load(source_group);original=g['candidate_binding']['model_identity']['model'];source_ref=record(source_group);files[topology+'/source-group.json']=source_group;ref=g['raw_trials'][0]['primary_ref'];original_csv=source_group.parent.parent/ref['relative_path'];assert record(original_csv)['sha256']==ref['sha256'];files[topology+'/source-rejected-burst.csv']=original_csv;comparison=R/(topology+'-source-control-comparison.json');assert all(v==0 for v in load(comparison)['maximum_absolute_soma_difference'].values());files[topology+'/source-control-comparison.json']=comparison;traces={};case=[]
  for ns in [1,2,4,8]:
   name=topology+'-Ns'+str(ns);N=R/name/'native';jobfile=R/(name+'-job.json');nativejob=load(jobfile);audit=audit_execution('probe',N,nativejob);assert audit['validity']=='valid';write(O/(name+'-audit.json'),audit);files[topology+'/'+name+'-audit.json']=O/(name+'-audit.json');names,data=rows(N/'probe_trial_1.csv');traces[ns]=(names,data);row=load(R/(name+'-result.json'));assert record(N/'probe_trial_1.csv')['sha256']==row['trace']['sha256'];peaks={}
   for ch in names[2:]:
    values=[r[ch]for r in data];maximum=max(values);peaks[ch]=dict(global_maximum=maximum,global_peak_time=data[values.index(maximum)]['time'],strict_local_maxima=[dict(time=data[i]['time'],value=values[i])for i in range(1,len(values)-1)if values[i]>values[i-1]and values[i]>=values[i+1]and values[i]>max(1e-8,maximum*.01)])
   case.append(dict(Ns=ns,model_revision=row['model_revision'],actual_parameters=row['actual_parameters'],peaks=peaks,full_native_audit=record(O/(name+'-audit.json')),diagnostic_global_peaks_only=True))
   files[topology+'/'+name+'/job.json']=jobfile;files[topology+'/'+name+'/result.json']=R/(name+'-result.json')
   for p in (R/name).rglob('*'):
    if p.is_file():
     assert not p.is_symlink();key=topology+'/'+name+'/'+p.relative_to(R/name).as_posix();files[key]=p
   guard()
  fresh=load(R/(topology+'-Ns1')/'native/initial-state.json')['identity']['model'];diff={}
  for field in ['nodes','caches']:
   left={v['path']:v for v in original[field]};right={v['path']:v for v in fresh[field]};diff[field]=dict(original_only=sorted(set(left)-set(right)),fresh_only=sorted(set(right)-set(left)),common_changed=[k for k in sorted(set(left)&set(right))if left[k]!=right[k]])
  diff['bindings']=dict(original_count=len(original['bindings']),fresh_count=len(fresh['bindings']),original_only=[v for v in original['bindings']if v not in fresh['bindings']],fresh_only=[v for v in fresh['bindings']if v not in original['bindings']]);write(O/(topology+'-identity-difference.json'),diff);files[topology+'/identity-difference.json']=O/(topology+'-identity-difference.json')
  names=traces[1][0];channels=names[2:];colours=['#185ca8','#ed8b20','#348947','#9641a4'];image_names=[]
  for normalized in [False,True]:
   fig,axes=plt.subplots(len(channels)+1,1,figsize=(16,3*(len(channels)+1)),sharex=True,squeeze=False);axes=axes[:,0]
   for ax,ch in zip(axes,channels):
    for colour,ns in zip(colours,[1,2,4,8]):
     rr=traces[ns][1];xx=[v['time']for v in rr];yy=[v[ch]for v in rr];scale=max(yy)if normalized else 1.;ax.plot(xx,[v/scale if scale else 0. for v in yy],color=colour,label='Ns='+str(ns),lw=1.8)
    ax.set_title(ch+'; '+('each curve / its own positive maximum'if normalized else'actual native potential'));ax.set_ylabel('relative amplitude'if normalized else'native units; SI unverified');ax.grid(True,alpha=.25);ax.legend(ncol=4);ax.set_xlim(0,1.8)
   rr=traces[1][1];axes[-1].step([v['time']for v in rr],[v['stimulus']for v in rr],where='post',color='#dc6d20');axes[-1].set_ylabel('actual generator');axes[-1].set_xlabel('Native absolute time [s]');axes[-1].grid(True,alpha=.25);fig.suptitle(topology.title()+'; fixed rejected geometry; change only Ns in the actual active physical bank\nFull native burst; not Train convergence or assigned-impulse certification',fontsize=14);fig.tight_layout(rect=(0,0,1,.95));name=topology+('-normalized'if normalized else'-native');fig.savefig(figures/(name+'.png'),dpi=120);fig.savefig(figures/(name+'.svg'));plt.close(fig);image_names.append(name+'.png')
  results.append(dict(topology=topology,source_group=source_ref,source_control_exact_waveform_match=True,cases=case,identity_difference=record(O/(topology+'-identity-difference.json')),figures=image_names));source_records[str(source_group)]=source_ref;gc.collect()
 assert not errors and _source_snapshot(A,q['actor_commit'])==before;write(O/'result.json',dict(cases=results,assigned_impulse_peak_not_inferred=True,global_maximum_diagnostic_only=True,new_model_calls=0,new_Train=False,scientific_verdict=None));files['analysis/result.json']=O/'result.json';files['analysis/figures.json']=O/'result.json'
 for p in figures.iterdir():files['analysis/figures/'+p.name]=p
 gallery='<!doctype html><meta charset="utf-8"><title>Fixed geometry Ns burst probes</title><style>body{font:16px system-ui;margin:24px}img{width:1920px;max-width:none}.canvas{overflow-x:auto}</style><h1>Ns=1,2,4,8: actual native bursts at fixed rejected geometry</h1><p>Scientific verdict, convergence and assigned-impulse validity are not inferred from the plotted global maxima. Raw input is retained; no downsampling.</p>'+''.join('<h2>'+r['topology']+'</h2>'+''.join('<div class="canvas"><img src="figures/'+n+'"></div>'for n in r['figures'])for r in results);(O/'index.html').write_text(gallery,'utf8');files['analysis/index.html']=O/'index.html';bundle=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);arc=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert hashlib.sha256((arc/'archive.root.json').read_bytes()).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189';primary=store(O/'bundle/primary.tar.xz',arc);reference=store(O/'bundle/bundle.json',arc);receipt=dict(kind='timelearner_fixed_rejected_geometry_eight_Ns_native_probe_primary',schema_version=1,bundle=reference,primary=primary,members=len(files),expanded_bytes=bundle['expanded_bytes'],probes=8,source_Ns1_exact_waveform_controls=2,original_partial_producer_failure_retained=True,assigned_impulse_peak_not_inferred=True,source_SDK_reattested=False,independent_native_data_audits=True,new_model_calls=0,scientific_verdict=None);cat=arc/'experiments/2026-11-30/Gen-Ns-fixed-geometry-eight-native-probes-20261130.json';write(cat,receipt)
 data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');assert load(data/'data.root.json')['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';cache=data/'cache/timelearner'/q['job_id'];volume=Reservations.open_existing(B/'resource-reservations-disk2tb.sqlite3');volume_lease=volume.reserve(q['job_id']+'-cache',[dict(path=str(cache),access='write')],ttl_seconds=600,demands=dict(disk_bytes=64*1024**2));cache.mkdir();shutil.copytree(figures,cache/'figures');shutil.copyfile(O/'index.html',cache/'index.html');shutil.copyfile(O/'result.json',cache/'result.json');assert _allocated_output_bytes(cache)<=64*1024**2
 for r in results:assert record(Path(r['source_group']['path']))==r['source_group']
 write(O/'terminal.json',dict(execution='completed',probes=8,result=record(O/'result.json'),receipt=receipt,catalogue_relative=cat.relative_to(arc).as_posix(),cache=str(cache),visual_review_complete=False,new_model_calls=0,new_Train=False,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()));volume.release(volume_lease['token'],note='Derived plots complete; native primary archived.');volume_lease=None
except BaseException as e:write(O/'failure.json',dict(reason=str(e),traceback=traceback.format_exc(),no_native_retry=True,new_model_calls=0));raise
finally:stop.set();thread.join(15);pool.release(lease['token'],note='Finite independent native probe analysis and plots closed.')
'''
ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(kind='timelearner_eight_fixed_geometry_Ns_native_probe_analysis',schema_version=1,job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/generated-catalogue-capture-20261130',actor_commit='7776d4a8a2e58e99725c81d5bd14d1cb97775cd3',matplotlib_libs='/home/user/Nmsdk-experiments/readbacks/Plotting-environment-worker4-20261130/site-packages',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),new_model_calls=0);(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=3*1024**3,wall=11000))
