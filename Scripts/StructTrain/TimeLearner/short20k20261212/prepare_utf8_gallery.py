"""Finite24-case retained-data analysis, gated by closed E/Data4 publication."""
import sys,json,hashlib,ast,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
W=Path(__file__).parent;R=W.parent.parent/'nmsdk';sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact,replicate_case
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
locations={}
for batch,attempt in ((1,3),(2,3),(1,4),(2,4)):
 job=f'short20k-reference-screen-b{batch}-20261212-a{attempt}';q=json.loads((W/job/'request.json').read_bytes())
 for row in q['cases']:
  ident=row['case_id'];case='readbacks/'+job+'/cases/'+ident;original='readbacks/'+q['reuse_first']['job_id']+'/cases/'+ident if attempt==3 else case
  assert ident not in locations;locations[ident]=dict(case=case,native=original+'/references-native',singles=[(original if attempt==3 and i==0 else case)+'/single-'+str(i)+'-native' for i in range(4)])
assert len(locations)==24
source=(W/'expanded-single-contrast-a2.py').read_text(encoding='utf-8-sig').replace('short20k-single-contrast-20261212-a2','short20k-all-reference-analysis-20261212-a2').replace('import sys,json,time,os,shutil','import sys,json,time,os,shutil,hashlib').replace('import Reservations\n','import Reservations,ReservationError\n')
start=source.index("source=M/'readbacks/");end=source.index(';main=Reservations',start)
source=source[:start]+"locations="+repr(locations)+";ids=list(locations);source_roots=sorted({(M/p).parent for r in locations.values() for p in [r['case']+'/placeholder',r['native']]+r['singles']})"+source[end:]
source=source.replace("[(source/i,'read') for i in ids]","[(p,'read') for p in source_roots]")
start=source.index(';disk=volume.reserve(');end=source.index("\n os.environ['MPLCONFIGDIR']",start)
source=source[:start]+";write(O/'main-reservation.json',lease);analysis_deadline=time.monotonic()+3600"+source[end:]
source=source.replace("disk_bytes=256*1024**2","disk_bytes=1024**3")
source=source.replace("case=source/ident;before=file_record(case/'result.json');closed=load(case/'result.json');assert closed['validity']=='valid';native=case/'references-native'", "case=M/locations[ident]['case'];assert time.monotonic()<analysis_deadline\n  if not (case/'result.json').is_file():rows.append(dict(case_id=ident,status='not_run_or_technical_incomplete',measurements_missing=True));continue\n  before=file_record(case/'result.json');closed=load(case/'result.json');assert closed['validity']=='valid';native=M/locations[ident]['native']")
source=source.replace("single=case/('single-'+str(ordinal)+'-native')","single=M/locations[ident]['singles'][ordinal]")
source=source.replace("zip(axes,(1500,100))","zip(axes,(1500,max(full_events)*1000+60))")
source=source.replace('first_group_geometry=geometry,peaks=peaks','reference_complete=closed[\'reference_complete\'],all_reference_groups=[{k:g[k] for k in (\'group_id\',\'purpose\',\'consumed\',\'rejection_reason\',\'logical_request\',\'selection\') if k in g} for g in archive[\'records\']],first_group_geometry=geometry,peaks=peaks')
source=source.replace(";volume.heartbeat(disk['token'],ttl_seconds=1800)","")
source=source.replace("primary=ArchiveContext(P,", "admission_deadline=min(analysis_deadline,time.monotonic()+600)\n while disk is None:\n  assert time.monotonic()<admission_deadline\n  try:disk=volume.reserve('dtl2-'+J,[dict(path=str(p),access='write') for p in (P/'objects',pub)],ttl_seconds=1800,demands=dict(disk_bytes=128*1024**2))\n  except ReservationError as error:\n   assert str(error) in ('reservation_capacity_exhausted','reservation_resource_conflict');time.sleep(2)\n write(O/'primary-reservation.json',disk)\n primary=ArchiveContext(P,")
source=source.replace('cases=2,recomputed_omission_traces=12,recomputed_single_windows=8','cases=len(rows),recomputed_omission_traces=sum(bool(r.get(\'four_single_positions_and_complete_windows_checked\')) for r in rows)*6,recomputed_single_windows=sum(bool(r.get(\'four_single_positions_and_complete_windows_checked\')) for r in rows)*4')
assert 'Полная пачка' in source and 'Потенциал сомы' in source and 'Один импульс' in source
start=source.index('   fig,axes=plt.subplots')
end=source.index('   for ext in ',start)
source=source[:start]+'''   import struct
   def curve_hash(x,y):
    return hashlib.sha256(b''.join(struct.pack('<dd',tx,vy) for tx,vy in zip(x,y,strict=True))).hexdigest()
   peaks=[dict(role=label,maximum=max(vy),peak_elapsed_ms=tx[vy.index(max(vy))],samples=len(vy)) for tx,vy,label in curves]
   omission=[]
   for k,trace in enumerate(decoded):
    x=[1000*(t-trace['spec']['begin']) for t in trace['times']]
    y=[v-trace['baseline'][channel] for v in trace['raws'][channel]]
    assert len(x)==len(y)==30001 and max(abs(a-b) for a,b in zip(x,times))<1e-6
    label='Полная пачка' if k==0 else 'Повтор пачки' if k==5 else 'Без импульса '+str(k)
    omission.append((x,y,label))
   fingerprints=[curve_hash(x,y) for x,y,_ in curves+omission[1:]]
   maxima=[dict(maximum=max(y),peak_elapsed_ms=x[y.index(max(y))]) for x,y,_ in omission]
   fig,axes=plt.subplots(2,2,figsize=(11.69,8.27))
   for line,series in enumerate((curves,omission)):
    for col,limit in enumerate((1500,max(full_events)*1000+60)):
     ax=axes[line,col]
     for k,(x,y,label) in enumerate(series):
      ax.plot(x,y,label=label,lw=2.2 if not k else 1.15,ls='-' if not k else '--' if k<5 else ':',zorder=2 if not k else 3)
     ax.set_xlim(0,limit);ax.grid(alpha=.21);ax.set_xlabel('Время от начала окна, мс')
     if not col:ax.set_ylabel('Изменение потенциала сомы')
     ax.set_title(('Одиночные импульсы' if not line else 'Удаление импульсов')+(' • полное окно' if not col else ' • начало отклика'))
    fig.legend(*axes[line,0].get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.5,.465 if not line else .018),ncol=len(series),fontsize=9,frameon=False)
   _,_,top,norm,cap,span=ident.split('-')
   verdict='Опора принята' if geometry['geometry']['validity']=='valid' else 'Назначение неоднозначно'
   fig.suptitle(f'{top.title()}/{norm.title()}, {cap[1:-2]} пФ, {span[1:]} мс, 20000 Гц. Первый вход. {verdict}',fontsize=14,y=.98)
   fig.subplots_adjust(left=.095,right=.975,bottom=.14,top=.89,hspace=.71,wspace=.22)
'''+source[end:]
source=source.replace('first_group_geometry=geometry,peaks=peaks','first_group_geometry=geometry,peaks=peaks,curve_sha256=fingerprints,omission_maxima=maxima')
source=source.replace('128*1024**2','512*1024**2').replace('disk_bytes=1024**3','disk_bytes=2*1024**3')
source=source.replace("Recompute two closed 20k reference groups and plot all six omissions.","Render all closed first groups and singles, with explicit UTF-8 labels.")
source=source.replace("Twelve retained reference traces recomputed and plotted","Retained reference traces recomputed and plotted")
source=source.replace("for path in [O/'result.json',Path(__file__)]+list(figures.iterdir()):", "assert sum(f.stat().st_size for f in figures.iterdir())<240*1024**2\n for path in [O/'result.json',Path(__file__)]+list(figures.iterdir()):")
source=source.replace("  reference=store(path,primary);", "  main.heartbeat(lease['token'],ttl_seconds=1800);volume.heartbeat(disk['token'],ttl_seconds=1800)\n  reference=store(path,primary);")
gate="""proof_path=P/'runs/short20k-search-archive-bridge-20261212-a2/reference-tail.json'
while not proof_path.exists():
 assert time.time()<STOP;time.sleep(10)
gate=json.loads(proof_path.read_bytes());assert gate['replica_verified'] and gate['resource_closure_verified'] and gate['source_namespace_unchanged']
first_two=json.loads((B/'readbacks/short20k-first-two-source-publication-20261212-a1/terminal.json').read_bytes());assert first_two['replica_verified']
""".replace('STOP',str(json.loads((W/'start.json').read_bytes())['stop_new_operations_unix']))
source=source.replace('\ntry:\n lease=','\n'+gate+'try:\n lease=',1);ast.parse(source)
if '--check' in sys.argv:
 print('UTF8',source.count('Полная пачка'),len(source));(W/'checked-gallery-worker.py').write_bytes(source.encode('utf8'));sys.exit()
job='short20k-all-reference-analysis-20261212-a2';C=W/job;C.mkdir();(C/'worker.py').write_bytes(source.encode());q=dict(job_id=job,kind='dendr_timelearner2_finite_retained_reference_analysis',schema_version=1,worker_sha256=hashlib.sha256((C/'worker.py').read_bytes()).hexdigest(),locations=locations,maximum_conditions=24,Native_calls=0,new_scientific_windows=0,wait_for_closed_and_verified_reference_sources=True);write_json_record(C/'request.json',q,output_root=C)
ctx=contexts(json.loads((W.parent/'matrix-manager-20261211-a11/storage.json').read_bytes()));P=ctx['primary'].checked();pub=P/'runs'/(job+'-declaration');pub.mkdir()
for path in list(C.iterdir())+[Path(__file__)]:
 if path.parent==C:
  for context in ctx.values():copy_exact(path,context.checked()/'incoming'/job/path.name)
 write_json_record(pub/(path.name+'.archive.json'),store(path,ctx['primary']),output_root=pub)
assert replicate_case(ctx,pub.name)['all_destinations_verified']
code='''import json,shutil,subprocess,hashlib
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');J='short20k-all-reference-analysis-20261212-a2';C=B/'controls'/J;assert not C.exists();shutil.copytree(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data/incoming')/J,C);q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
subprocess.run(['systemd-run','--user','--unit=dendr-timelearner2-'+J+'.service','--property=MemoryMax=4294967296','--property=MemorySwapMax=0','--property=RuntimeMaxSec=145000','/usr/bin/python3','-B',str(C/'worker.py')],capture_output=True,check=True)
r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+J+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True,check=True);print(json.dumps(dict(job=J,handle=r.stdout,Native_calls=0)))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;v=json.loads(r.stdout);write_json_record(W/(job+'-launch.json'),v,output_root=W);print(json.dumps(v))
