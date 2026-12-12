"""Recompute two closed 20k reference groups and plot all six omissions."""
import sys,json,time,os,shutil
from pathlib import Path
sys.dont_write_bytecode=True
B=Path('/home/user/dendr-timelearner2');H=Path('/home/user/timelearner-refactor');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');S=M/'sdk/short20k-sdk-20261212-a1';J='short20k-reference-contrast-20261212-a2';O=B/'readbacks'/J;assert not O.exists();O.mkdir();sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.composite_primary import capture_primary_blobs,filesystem_primary_resolver
from Scripts.StructTrain.TimeLearner.matched_omission_evidence import _trace
from Scripts.StructTrain.TimeLearner.matched_omission_portable import audit_portable_matched_evidence
from Scripts.StructTrain.TimeLearner.candidate_window_archive_evidence import _geometry
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext,replicate
from Scripts.StructTrain.TimeLearner.external_archive import store
source=M/'readbacks/short20k-reference-screen-b1-20261212-a4/cases';ids=['short20k-ref-classic-rs-c25pf-d25','short20k-ref-classic-ns-c1000pf-d25'];main=Reservations.open_existing(H/'resource-reservations.sqlite3');volume=Reservations.open_existing(H/'resource-reservations-disk2tb.sqlite3');lease=disk=None;P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data');R=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data');pub=P/'runs'/J
def write(p,v):
 with p.open('x') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 lease=main.reserve('dtl2-'+J,[dict(path=str(p),access=a) for p,a in [(source/i,'read') for i in ids]+[(S,'read'),(O,'write')]],ttl_seconds=1800,demands=dict(memory_bytes=4*1024**3,disk_bytes=256*1024**2,slots=1));disk=volume.reserve('dtl2-'+J,[dict(path=str(p),access='write') for p in (P/'objects',pub)],ttl_seconds=1800,demands=dict(disk_bytes=64*1024**2));write(O/'reservations.json',dict(main=lease,primary=disk))
 os.environ['MPLCONFIGDIR']=str(O/'matplotlib-cache');import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'path.simplify':False,'svg.fonttype':'none'});figures=O/'figures';figures.mkdir();rows=[]
 for ident in ids:
  case=source/ident;before=file_record(case/'result.json');closed=load(case/'result.json');assert closed['validity']=='valid';native=case/'references-native'
  with artifact_scope(native):
   execution=load(native/'execution.json');package=load(native/execution['package_path']);history=package.get('historical_state',package);archive=history['measurement_archive'];record=archive['records'][0];portable=record['native_group'];sp=portable['specification'];group=dict(group_id=record['group_id'],source_pattern_sha256=sp['pattern_hash'],assigned_input=sp['assigned_input'],assigned_channel=sp['channel'],physical_channel_paths=sp['physical_channel_paths'],policy=portable['policy'])
   primary=capture_primary_blobs(archive['primary_blobs'],[r['primary_ref'] for group_record in archive['records'] for r in group_record['raw_trials']],archive['maximum_total_primary_bytes'],external_resolver=filesystem_primary_resolver(native));decoded=[]
   for index,trace in enumerate(portable['traces']):decoded.append(_trace(trace['native_evidence'],dict(path=trace['relative_path'],presented_ordinals=trace['presented_ordinals'],sha256=trace['sha256']),primary[trace['relative_path']],group,index,expected_input_id=record['logical_request']['input_id']))
   audit_portable_matched_evidence(portable,{t['relative_path']:primary[t['relative_path']] for t in portable['traces']});geometry=_geometry(record,archive['protocol'],decoded);assert geometry==record['selection'] and len(decoded)==6
   channel=sp['channel'];peaks=[]
   fig,axes=plt.subplots(1,2,figsize=(10,4));labels=['Полный до','Без 1','Без 2','Без 3','Без 4','Полный после']
   for index,trace in enumerate(decoded):
    times=[1000*(t-trace['spec']['begin']) for t in trace['times']];values=[v-trace['baseline'][channel] for v in trace['raws'][channel]];maximum=max(values);frame=values.index(maximum);peaks.append(dict(role=labels[index],maximum=maximum,peak_elapsed_ms=times[frame],samples=len(values)))
    for ax in axes:ax.plot(times,values,label=labels[index],lw=1.5 if index==0 else .9,ls='--' if index==5 else '-')
   for ax,limit in zip(axes,(1500,100)):
    ax.set_xlim(0,limit);ax.grid(alpha=.2);ax.set_xlabel('Время от начала окна, мс')
   axes[0].set_ylabel('Потенциал сомы за вычетом исходного уровня');axes[0].set_title('Полное окно');axes[1].set_title('Начальная область отклика');fig.suptitle(ident.replace('short20k-ref-','')+'; 20000 Гц; вход 1\n'+('Опора принята' if closed['reference_complete'] else 'Неоднозначная опора'),fontsize=11);fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',ncol=6,fontsize=8);fig.tight_layout(rect=(0,.08,1,.85))
   for ext in ('png','svg','pdf'):fig.savefig(figures/(ident+'.'+ext),dpi=180)
   plt.close(fig);rows.append(dict(case_id=ident,source_result=before,configuration=history['configuration'],first_group_geometry=geometry,peaks=peaks,six_traces_and_geometry_independently_recomputed=True))
  assert file_record(case/'result.json')==before;main.heartbeat(lease['token'],ttl_seconds=1800);volume.heartbeat(disk['token'],ttl_seconds=1800)
 write(O/'result.json',dict(execution='completed',validity='valid',cases=rows,Native_calls=0,new_scientific_windows=0,criterion_changed=False,visual_review_complete=False))
 primary=ArchiveContext(P,'dendr-timelearner2','5cbbc5fc-e234-404b-939b-62ee332464f2','96685a22-e756-46c2-aa94-0072ba026f60','primary');replica=ArchiveContext(R,'dendr-timelearner2','5cbbc5fc-e234-404b-939b-62ee332464f2','bdce05f4-ffe2-467a-a71d-0748dc269d40','replica');primary.checked();replica.checked();pub.mkdir();review=pub/'review-PNG';review.mkdir()
 for path in [O/'result.json',Path(__file__)]+list(figures.iterdir()):
  reference=store(path,primary);replicate(reference,primary,replica)
  for root in (P,R):folder=root/'runs'/J;folder.mkdir(parents=True,exist_ok=True);write(folder/(path.name+'.archive.json'),reference)
  if path.suffix=='.png':shutil.copyfile(path,review/path.name)
 write(O/'terminal.json',dict(execution='completed',validity='valid',cases=2,recomputed_traces=12,replica_verified=True,Native_calls=0))
finally:
 if disk:volume.release(disk['token'],note='Closed reference contrast publication; no Native')
 if lease:main.release(lease['token'],note='Twelve retained reference traces recomputed and plotted; no Native')
