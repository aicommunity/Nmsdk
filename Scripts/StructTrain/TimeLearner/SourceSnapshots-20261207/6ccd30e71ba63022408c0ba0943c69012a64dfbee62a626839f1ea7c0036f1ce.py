from pathlib import Path
import os,sys,json,hashlib,subprocess,shutil,traceback
sys.dont_write_bytecode=True;c=Path(__file__).resolve().parent
sys.path.insert(0,'/home/user/Nmsdk-operators/shared-sdk-recognition-fr555')
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
out=Path('/home/user/Nmsdk-experiments/Classic-cap24-search-history-recovered-fr704');out.mkdir()
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 old=Path('/home/user/Nmsdk-experiments/Classic-cap24-search-history-analysis-fr703');identity=load(old/'owner.json')
 try:
  f=Path('/proc',str(identity['pid']),'stat').read_text().rsplit(')',1)[1].split();assert f[19]!=str(identity['start_ticks'])or f[0]in('Z','X')
 except FileNotFoundError:pass
 failure=load(old/'failure.json');assert failure['error'].startswith('file changed during provenance capture: /mnt/disk4tb/')
 nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive');assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 path=nas/'experiments/2026-11-28/Classic-cap24-search-history-analysis-fr703.json';raw=path.read_bytes();catalog=json.loads(raw)
 source_ref=dict(relative_path=str(path.relative_to(nas)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 package=out/'package';package.mkdir()
 for name in ['bundle.json','primary.tar.xz']:shutil.copyfile(resolve(catalog['objects'][name],nas),package/name)
 restored=restore_native_bundle(package/'bundle.json',out/'restored',compatibility=RETAIN_ALIASES);assert restored['archive_members_verified']==catalog['members']
 root=out/'restored';a=load(root/'analysis.json');assert(root/'analysis.json').read_bytes()==(old/'analysis.json').read_bytes()
 assert a['source_summary']['sha256']=='60444e46d1e15c8b952cd9941ffc2cc0a14e59320a8af4e2d2080d1c5024a505'
 assert load(root/'source-before.json')==load(root/'source-after.json')
 for name in ['source_catalog','independent_full_primary_catalog']:
  ref=a[name];data=(nas/ref['relative_path']).read_bytes();assert(len(data),hashlib.sha256(data).hexdigest())==(ref['bytes'],ref['sha256'])
 for r in a['source_code_records']:
  data=(root/'controls'/r['archived_path']).read_bytes();assert(len(data),hashlib.sha256(data).hexdigest())==(r['size'],r['sha256'])
 for r in load(root/'reader-loaded-files.json'):
  data=(root/'reader-loaded-bytes'/r['sha256']).read_bytes();assert(len(data),hashlib.sha256(data).hexdigest())==(r['size'],r['sha256'])
 scratch=out/'producer-controls.git';subprocess.run(['git','init','--bare',str(scratch)],check=True,capture_output=True);subprocess.run(['git','-C',str(scratch),'fetch',str(root/'controls.bundle'),'HEAD:refs/heads/verified'],check=True,capture_output=True)
 assert subprocess.check_output(['git','-C',str(scratch),'rev-parse','verified']).decode().strip()==catalog['controls_commit']
 for name in subprocess.check_output(['git','-C',str(scratch),'ls-tree','-r','--name-only','verified']).decode().splitlines():assert(root/'controls'/name).read_bytes()==subprocess.check_output(['git','-C',str(scratch),'show','verified:'+name])
 assert path.read_bytes()==raw
 bundle=out/'recovery-controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True)
 record=dict(kind='Classic_cap24_search_history_publication_recovery',schema_version=1,source_catalog=source_ref,all_published_members_verified=restored['archive_members_verified'],original_failure_preserved=store(old/'failure.json',nas),recovery_controls=store(bundle,nas),recovery_controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),analysis_not_recomputed=True,source_Runtime_checks_not_weakened=True,CIFS_catalog_verified_by_exact_read_bytes=True,new_Train=False,new_native_calculation=False,source_epoch=a['selected_measurement']['model_epoch'],selected_input_index=a['selected_measurement']['input_index'],scientific_verdict=None)
 target=nas/'experiments/2026-11-28/Classic-cap24-search-history-recovered-fr704.json';assert not target.exists();result=(json.dumps(record,indent=2)+'\n').encode();target.write_bytes(result);assert target.read_bytes()==result
 write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=dict(path=str(target),size=len(result),sha256=hashlib.sha256(result).hexdigest()),source_catalog=source_ref,verified_members=restored['archive_members_verified'],analysis_record=file_record(old/'analysis.json')))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
