"""Render all8 fresh historical trials on Elder, from retained primary DATA."""
import sys,json,time,hashlib,os,shutil
from pathlib import Path
sys.dont_write_bytecode=True
B=Path('/home/user/dendr-timelearner2');H=Path('/home/user/timelearner-refactor');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');S=M/'sdk/short20k-sdk-20261212-a1';J='short20k-historical-branch-figures-20261212-a2';O=B/'readbacks'/J;assert not O.exists();O.mkdir();sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.native_evidence import load
from Scripts.StructTrain.TimeLearner.artifact_context import artifact_scope
from Scripts.StructTrain.TimeLearner.recording_observations import load_recorded_observation
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext,replicate
archive='short20k-historical-source-publication-20261212-a1';controller='short20k-historical-replay-20261212-a3';source=B/'archive-restores'/archive/controller/'cases/branch-rs-c250pf-480ms';native=source/'f2000-native';main=Reservations.open_existing(H/'resource-reservations.sqlite3');volume=Reservations.open_existing(H/'resource-reservations-disk2tb.sqlite3');lease=disk=None
P=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data');R=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Data');pub=P/'runs'/J
def write(p,v):
 with p.open('x') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 lease=main.reserve('dtl2-'+J,[dict(path=str(p),access=a) for p,a in [(source,'read'),(S,'read'),(O,'write'),(B/'readbacks'/archive,'read')]],ttl_seconds=1800,demands=dict(memory_bytes=4*1024**3,disk_bytes=256*1024**2,slots=1))
 disk=volume.reserve('dtl2-'+J,[dict(path=str(p),access='write') for p in (P/'objects',pub)],ttl_seconds=1800,demands=dict(disk_bytes=64*1024**2));write(O/'reservations.json',dict(main=lease,primary=disk))
 result=load(source/'result.json');bundle=load(B/'readbacks'/archive/'package/bundle/bundle.json');member=controller+'/cases/branch-rs-c250pf-480ms/result.json';record=file_record(source/'result.json');assert bundle['members'][member]==dict(bytes=record['size'],sha256=record['sha256']) and result['new_physical_windows']==8 and result['counts']['TP']==1 and result['counts']['TN']==7
 os.environ['MPLCONFIGDIR']=str(O/'matplotlib-cache');import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'path.simplify':False,'svg.fonttype':'none'});figures=O/'figures';figures.mkdir();records=[]
 with artifact_scope(native):
  for i,trial in enumerate(result['trials']):
   main.heartbeat(lease['token'],ttl_seconds=1800);volume.heartbeat(disk['token'],ttl_seconds=1800)
   obs=load_recorded_observation(native/('trial-'+str(i)+'.json'));assert obs['complete'] and obs['valid'] and not obs['censored'] and obs['trial_id']==trial['trial_id'] and obs['model_before']==obs['model_after']==result['source_revision'] and len(obs['samples'])==4001
   origin=obs['begin'];times=[1000*(s['time']-origin) for s in obs['samples']];events=[1000*(t-origin) for t in obs['stimulus_times']];spikes=[1000*(t-origin) for t in obs['spike_times']];fig,axes=plt.subplots(3,2,figsize=(10,6),sharex='col',gridspec_kw={'height_ratios':[1,2,2]})
   for col,maximum in enumerate((2000,max(events)+30)):
    axes[0,col].vlines(events,0,1,color='#333333');axes[0,col].set_ylim(-.1,1.2);axes[0,col].set_title('Полное окно' if col==0 else 'Участок ответа')
    for channel in range(len(obs['samples'][0]['soma'])):axes[1,col].plot(times,[s['soma'][channel] for s in obs['samples']],label='Сома '+str(channel+1),lw=1)
    axes[2,col].plot(times,[s['lt_potential'] for s in obs['samples']],color='#0072B2');axes[2,col].axhline(result['threshold'],color='#D55E00',ls='--',lw=1)
    for t in spikes:axes[2,col].axvline(t,color='#009E73',ls=':',lw=1.3)
    for row in range(3):axes[row,col].set_xlim(0,maximum);axes[row,col].grid(alpha=.2)
    axes[2,col].set_xlabel('Время от начала окна, мс')
   axes[0,0].set_ylabel('Входные события');axes[1,0].set_ylabel('Потенциал сомы');axes[2,0].set_ylabel('Потенциал низкопороговой зоны');axes[1,0].legend(fontsize=8,loc='upper right')
   fig.suptitle('Branch/Rs, 250 пФ, 480 мс, 2000 Гц; паттерн '+str(i+1)+'; '+trial['classification']+'\nСброс перед каждым паттерном; порог '+format(result['threshold'],'.8g'),fontsize=11);fig.tight_layout(rect=(0,0,1,.92))
   for extension in ('png','svg','pdf'):
    path=figures/('branch-rs-historical-'+str(i)+'.'+extension);fig.savefig(path,dpi=180);records.append(file_record(path))
   plt.close(fig)
 primary=ArchiveContext(P,'dendr-timelearner2','5cbbc5fc-e234-404b-939b-62ee332464f2','96685a22-e756-46c2-aa94-0072ba026f60','primary');replica=ArchiveContext(R,'dendr-timelearner2','5cbbc5fc-e234-404b-939b-62ee332464f2','bdce05f4-ffe2-467a-a71d-0748dc269d40','replica');primary.checked();replica.checked();pub.mkdir();review=pub/'review-PNG';review.mkdir()
 write(O/'result.json',dict(execution='completed',validity='valid',source_result=record,source_bundle_member=member,source_archive=archive,figures=records,patterns=8,all_samples_retained=True,Native_calls=0,new_scientific_windows=0,visual_review_complete=False))
 for path in [O/'result.json',Path(__file__)]+list(figures.iterdir()):
  reference=store(path,primary);replicate(reference,primary,replica)
  for root in (P,R):folder=root/'runs'/J;folder.mkdir(parents=True,exist_ok=True);write(folder/(path.name+'.archive.json'),reference)
  if path.suffix=='.png':shutil.copyfile(path,review/path.name)
 write(O/'terminal.json',dict(execution='completed',validity='valid',patterns=8,PNG=8,source_unchanged=file_record(source/'result.json')==record,replica_verified=True,Native_calls=0))
finally:
 if disk:volume.release(disk['token'],note='Eight archived historical figure sources and E/Data4 publication closed')
 if lease:main.release(lease['token'],note='Eight archived historical figure sources and rendering closed; no Native')
