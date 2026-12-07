from pathlib import Path
import datetime,hashlib,json,os,subprocess,sys,traceback
sys.dont_write_bytecode=True
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes())
source=Path('/home/user/Nmsdk-operators/search-summary9-fr793');sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,ALIAS_ADAPTER,_alias
from Scripts.StructTrain.TimeLearner.artifact_bundle import verify_pipeline_archive
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
out=Path('/home/user/Nmsdk-experiments/Branch-Rs-primary-publish-fr799');out.mkdir();log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
registry=lease=None
def load(p):return json.loads(p.read_bytes())
def write(p,z):p.write_bytes((json.dumps(z,indent=2,allow_nan=False)+'\n').encode())
def git(p,*args):return subprocess.check_output(['git','-C',str(p),*args])
def alive(z):
 try:s=Path('/proc',str(z['pid']),'stat').read_text().rsplit(')',1)[1].split();return s[19]==str(z['start_ticks'])and s[0]not in('Z','X')and Path('/proc/sys/kernel/random/boot_id').read_text().strip()==z['boot_id']
 except FileNotFoundError:return False
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 old=Path('/home/user/Nmsdk-experiments/branch-Rs-primary-analysis-fr794');train=Path('/home/user/Nmsdk-experiments/branch-resistance-cap8-cold-fr766');controls=Path('/home/user/Nmsdk-experiments/branch-resistance-cap8-cold-controls-fr766');nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
 assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 assert not alive(load(old/'owner.json')) and not alive(load(train/'owner.json'))
 for record in q['audit_records'].values():assert file_record(Path(record['path']))==record
 tests=load(old/'tests.json');assert(tests['tests'],tests['failures'],tests['errors'],tests['skipped'])==(23,0,0,0)
 report=load(old/'search-history.json');summary=load(old/'analysis-summary.json');assert report['data_audit']['run_evidence_consistent'] and report['native_execution_attested']is False and summary['outcome']=='budget_exhausted' and summary['reason']=='maximum_sweeps_exhausted'
 for phase in ['preflight','factor-preflight','train']:assert inspect(train/phase/'process/contained')['all_processes_closed']
 assert file_record(train/'train/run-manifest.json')['sha256']==report['source_manifest']['sha256']
 before=_source_snapshot(source,q['source_commit']);assert before==load(old/'source-before.json');write(out/'source-before.json',before)
 runtime=load(controls/'runtime.json');closure=source_closure(Path('/home/user/Nmsdk'));assert closure==runtime['source_closure']
 registry=Reservations.open_existing(Path('/home/user/Nmsdk-experiments/resource-reservations.sqlite3'));lease=registry.reserve('Branch-Rs-primary-publish-fr799',[dict(path=str(p),access=a)for p,a in [(source,'read'),(train,'read'),(old,'read'),(c,'read'),(out,'write')]],ttl_seconds=3600,demands=dict(slots=1,memory_bytes=8*1024**3,disk_bytes=4*1024**3));write(out/'reservation.json',lease)
 files={};aliases=[]
 for role,directory in [('training',train),('analysis23',old),('previous_failed_analysis',Path('/home/user/Nmsdk-experiments/branch-Rs-primary-analysis-fr787'))]:
  for f in directory.rglob('*'):
   name=role+'/'+f.relative_to(directory).as_posix()
   if f.is_symlink():
    assert role=='training' and _alias(name) and f.is_file() and f.resolve().parent==f.parent.resolve()
    aliases.append(dict(logical_name=name,original_link=os.readlink(f),resolved_target=str(f.resolve()),sha256=file_record(f.resolve())['sha256']))
   if f.is_file():files[name]=f
 assert len(aliases)==3;write(out/'original-glog-aliases.json',aliases)
 control_rows=[]
 for role,directory in [('training',controls),('failed_analysis',Path('/home/user/Nmsdk-experiments/branch-Rs-primary-analysis-controls-fr787')),('analysis23',Path('/home/user/Nmsdk-experiments/branch-Rs-primary-analysis-controls-fr794')),('source_delivery',Path('/home/user/Nmsdk-experiments/search-summary9-source-controls-fr793')),('publisher',c)]:
  assert not git(directory,'status','--porcelain');commit=git(directory,'rev-parse','HEAD').decode().strip()
  for name in git(directory,'ls-tree','-r','--name-only','HEAD').decode().splitlines():
   f=directory/name;assert f.read_bytes()==git(directory,'show','HEAD:'+name);files['controls/'+role+'/'+name]=f
  bundle=out/(role+'-controls.bundle');subprocess.run(['git','-C',str(directory),'bundle','create',str(bundle),'HEAD'],capture_output=True,check=True);subprocess.run(['git','-C',str(directory),'bundle','verify',str(bundle)],capture_output=True,check=True);files['control-bundles/'+role+'.bundle']=bundle;control_rows.append(dict(role=role,commit=commit,exact_tracked_bytes=True))
 for f in (source/'Scripts/StructTrain/TimeLearner').glob('*.py'):files['reader-code/'+f.name]=f
 app_ini=Path(runtime['app_ini']['path']);assert file_record(app_ini)==runtime['app_ini'];files['runtime/deployed.ini']=app_ini
 loaded=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'publisher-loaded-files.json',loaded)
 for record in loaded:
  f=Path(record['path']);assert file_record(f)==record;files['actual-publisher-loaded-bytes/'+record['sha256']]=f
 assert _source_snapshot(source,q['source_commit'])==before and source_closure(Path('/home/user/Nmsdk'))==closure;write(out/'source-after.json',before)
 for f in out.iterdir():
  if f.is_file()and f.name!='worker.log':files['publisher/'+f.name]=f
 assert sum(f.stat().st_size for f in files.values())<4*1024**3
 packed=create_native_bundle(files,out/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
 proof=verify_pipeline_archive(out/'packed/primary.tar.xz',packed,maximum_bytes=4*1024**3,compatibility=ALIAS_ADAPTER);write(out/'archive-closure.json',proof)
 catalog=dict(kind='Branch_tip_resistance_cold_train_complete_primary_and_search_history',schema_version=1,members=len(packed['members']),expanded_bytes=packed['expanded_bytes'],objects={n:store(out/'packed'/n,nas)for n in ['bundle.json','primary.tar.xz']},analysis_summary=summary,production_run_inventory=proof,controls=control_rows,original_glog_aliases=aliases,passed_server_tests=23,new_Train=False,new_native_calculation=False,full_primary_independent_readback_pending=True,scientific_verdict=None)
 target=nas/'experiments/2026-11-28/Worker4-Branch-Rs-cold-primary-analysis-fr799.json';assert not target.exists();write(target,catalog);reference=store(target,nas)
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=file_record(target),catalog_reference=reference,members=len(packed['members']),training_outcome=summary['outcome'],reason=summary['reason'],observed_candidates=summary['observed_candidates'],passed_server_tests=23,classification_performed=False,new_Train=False,independent_readback_pending=True))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
finally:
 if lease is not None:registry.release(lease['token'],note='Closed Branch primary publisher finishing; scientific Train not repeated')
