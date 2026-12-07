from pathlib import Path
import sys,os,json,shutil,traceback
sys.dont_write_bytecode=True;b=Path('/home/user/timelearner-refactor');sys.path.insert(0,str(b/'source-Linux-cadence32-elder-ep11'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIAS_ADAPTER
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.external_archive import store,_root
nas=_root('/mnt/nmsdk-structtrain-archive');out=nas/'operations/timelearner/Elder-cadence-closed10-primary-fr14';out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()));assert shutil.disk_usage(nas).free>=8*1024**3;assert int(next(x.split()[1]for x in Path('/proc/meminfo').read_text().splitlines()if x.startswith('MemAvailable:')))*1024>=4*1024**3
 name='classic-q3-cadence32-elder-ep11';phases=[cadence+'-r'+str(rotation)+'-'+policy for cadence,rotations in [('long',[6,7]),('short',[0,1,2])]for rotation in rotations for policy in ['reset','preserve']];assert len(phases)==10;sources={};cases=[];loaded=[]
 for phase in phases:
  native=b/'readbacks'/(name+'-'+phase);controller=b/'readbacks'/name/phase;terminal=load(controller/'terminal.json');assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['complete_observations']==8 and terminal['frozen_model_verified'];closure={k:inspect(p/'process/contained')for k,p in [('native',native),('controller',controller)]};assert all(v['all_processes_closed']for v in closure.values())
  scope=dict(phase=phase,terminal=terminal,closed_groups=closure,whole_matrix_closed=False,scientific_verdict=None);write(out/('scope-'+phase+'.json'),scope);sources['scopes/'+phase+'.json']=out/('scope-'+phase+'.json');cases.append(scope)
  for prefix,where in [('run',native),('controller',controller)]:
   for p in where.rglob('*'):
    if p.is_file():sources['cases/'+phase+'/'+prefix+'/'+p.relative_to(where).as_posix()]=p
   records=where/'process/loaded-files.json'
   if records.exists():
    for r in load(records):
     p=Path(r['path']);assert file_record(p)==r;member='actual-loaded-bytes/'+r['sha256'];sources[member]=p;loaded.append(dict(phase=phase,role=prefix,record=r,primary_member=member))
 write(out/'actual-loaded-files.json',loaded);sources['actual-loaded-files.json']=out/'actual-loaded-files.json'
 for n in ['matrix-design.json','actual-source.json','scope-gate-accepted.json']:sources['matrix/'+n]=b/'readbacks'/name/n
 sources['declaration/request.json']=b/'requests'/name/'request.json';sources['collector.py']=Path(__file__);assert sum(x.stat().st_size for x in sources.values())<=8*1024**3;packed=create_native_bundle(sources,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True);included=verify_pipeline_archive(out/'packed/primary.tar.xz',packed,maximum_bytes=8*1024**3,compatibility=ALIAS_ADAPTER);assert included['run_snapshots_verified']==10;refs={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']};record=dict(kind='timelearner_closed_cadence_ten_complete_primary',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],phases=phases,cases=cases,objects=refs,inclusion=included,all10_native_and_controller_groups_closed=True,all_actual_loaded_native_and_controller_bytes_included=True,whole_matrix_closed=False,independent_restoration_pending=True,new_Train=False,new_threshold=False,scientific_verdict=None);cat=nas/'experiments/2026-11-27/Elder-cadence-closed10-primary-fr14.json';write(cat,record);write(out/'terminal.json',dict(execution='completed',catalog=file_record(cat),members=record['members'],cases=10))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));traceback.print_exc();raise
