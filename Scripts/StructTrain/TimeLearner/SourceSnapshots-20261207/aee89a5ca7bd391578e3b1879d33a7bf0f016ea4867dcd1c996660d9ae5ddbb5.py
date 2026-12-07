from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent
source=Path('/home/user/Nmsdk');sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record,loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle,RETAIN_ALIASES
out=Path('/home/user/Nmsdk-experiments/Classic-cap24-1274-reader-accepted-fr707');out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 before=_source_snapshot(source,'cc081c8c3a9f8524fdb462153a13b016bdaee8a8');write(out/'source-before.json',before);assert shutil.disk_usage('/').free>33*1024**3
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 ref=dict(relative_path='experiments/2026-11-28/Classic-cap24-1274-independent-fr685.json',bytes=3090,sha256='1530065f4b409e27042a6071057870ba229fc20dd1372f6318768a063bc1fb67')
 raw=(nas/ref['relative_path']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(ref['bytes'],ref['sha256']);catalog=json.loads(raw)
 package=out/'package';package.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
 restoration=restore_native_bundle(package/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restoration['archive_members_verified']==catalog['members']
 root=out/'restored';a=load(root/'analysis.json');assert a==catalog['analysis'] and a['primary_members']==1274 and a['full_production_audit_matches_original'] and a['physical_projection_bytes_equal'] and not a['completed_boundary'] and a['training_outcome']=='budget_exhausted'
 assert load(root/'source-before.json')==load(root/'source-after.json')
 for label in ['before','after']:
  for r in load(root/(label+'-loaded-files.json')):
   data=(root/'actual-reader-loaded-bytes'/r['sha256']).read_bytes();assert(len(data),hashlib.sha256(data).hexdigest())==(r['size'],r['sha256'])
 scratch=out/'peer-controls.git';subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(root/'controls.bundle'),'HEAD:refs/heads/verified'],check=True,capture_output=True)
 assert subprocess.check_output(['git','-C',str(scratch),'rev-parse','verified']).decode().strip()==catalog['reader_controls_commit']
 for name in subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','verified']).decode().splitlines():assert(root/'controls'/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','verified:'+name])
 data=(root/'physical-model-DATA.json').read_bytes();assert(len(data),hashlib.sha256(data).hexdigest())==(20163211,'1e0336fff5ed2d05fe65e898cbd2bd011d8f04669e63698bb6017583ea12d175')
 r=a['source_catalog'];raw=(nas/r['relative_path']).read_bytes();assert(len(raw),hashlib.sha256(raw).hexdigest())==(r['bytes'],r['sha256'])
 result=dict(kind='Classic_cap24_complete_primary_peer_reader_acceptance',schema_version=1,peer_reader_catalog=ref,peer_members=catalog['members'],original_primary_members=1274,whole_peer_bundle_restored=True,peer_Git_and_loaded_bytes_verified=True,physical_DATA_bytes_verified=True,full_original_production_audit_equals_saved=a['full_production_audit_matches_original'],original_primary_catalog_hash_verified=True,training_outcome='budget_exhausted',completed_boundary=False,new_native_calculation=False,new_Train=False,classification_performed=False,original_closed_native_ownership_not_reattested=True,auxiliary_final_publisher_loaded_map=a['auxiliary_final_publisher_loaded_map'],full_stage_or_goal_acceptance=False,scientific_verdict=None)
 write(out/'analysis.json',result);assert _source_snapshot(source,'cc081c8c3a9f8524fdb462153a13b016bdaee8a8')==before;write(out/'source-after.json',before)
 maps=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'loaded-files.json',maps);folder=out/'actual-reader-loaded-bytes';folder.mkdir()
 for r in maps:
  assert file_record(Path(r['path']))==r;dest=folder/r['sha256']
  if not dest.exists():shutil.copyfile(r['path'],dest)
  assert(dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())==(r['size'],r['sha256'])
 files={p.relative_to(out).as_posix():p for p in out.rglob('*') if p.is_file() and p.name!='worker.log' and not any(part in ['package','restored'] or part.endswith('.git')for part in p.relative_to(out).parts)}
 for name in ['.gitattributes','worker.py']:files['controls/'+name]=c/name
 bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle
 packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True);accepted=dict(kind=result['kind']+'_evidence',schema_version=1,objects={n:store(out/'evidence'/n,nas)for n in ['bundle.json','primary.tar.xz']},members=len(packed['members']),analysis=result,controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),scientific_verdict=None)
 target=nas/'experiments/2026-11-28/Classic-cap24-complete-primary-accepted-fr707.json';assert not target.exists();raw=(json.dumps(accepted,indent=2)+'\n').encode();target.write_bytes(raw);assert target.read_bytes()==raw
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),original_primary_members=1274,peer_members=catalog['members'],new_Train=False))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
