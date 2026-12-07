from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();queue=b/'controls/classic-policy4-actual-threshold-dk10';last=b/'jobs/classic-policy4-data3-midgap-eight-dk10'
ready=(queue/'terminal.json').exists()and(last/'terminal.json').exists()and not live(api,k,json.loads((queue/'owner.json').read_bytes()))
if not ready:print(json.dumps(dict(archive_prepared=False,source_not_closed=True,native_job_restarted=False)));sys.exit(0)
roots=['controls/classic-policy4-recognition-baseline-dj10','controls/physical-threshold-proposal-dk8','controls/classic-policy4-actual-threshold-dk10']
for name in ('classic-policy4-data2-identity-dj10','classic-policy4-data2-baseline8-dj10','classic-policy4-data3-midgap-dk10','classic-policy4-data3-midgap-eight-dk10'):
 roots.extend(['controls/'+name,'jobs/'+name,'jobs/'+name+'-inputs'])
files={}
for rel in roots:
 root=b/rel;assert root.resolve(strict=True)==root
 for owner in ('owner.json','supervisor-owner.json'):
  p=root/owner
  if p.exists():assert not live(api,k,json.loads(p.read_bytes())),str(p)
 for p in root.rglob('*'):
  assert not p.is_symlink()and not p.is_junction()
  if p.name=='owned-process.json':assert not live(api,k,json.loads(p.read_bytes())),str(p)
  if p.is_file():files[rel+'/'+p.relative_to(root).as_posix()]=p
for name in ('classic-policy4-data2-baseline8-dj10','classic-policy4-data3-midgap-eight-dk10'):
 terminal=json.loads((b/'jobs'/name/'terminal.json').read_bytes());assert terminal['execution']=='completed'and terminal['validity']=='valid'and terminal['complete_observations']==8
c=b/'controls/classic-policy4-full-recognition-archive-dk16';assert not c.exists();c.mkdir();package=create_native_bundle(files,c/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
record=dict(kind='timelearner_Classic_policy4_closed_DATA2_and_DATA3_full_primary_archive',schema_version=1,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),roots=roots,members=len(files),expanded_bytes=package['expanded_bytes'],primary=file_record(c/'package/primary.tar.xz'),bundle=file_record(c/'package/bundle.json'),actual_result=json.loads((queue/'terminal.json').read_bytes()),all_native_source_owners_closed=True,source_data_deleted=False,external_publication_pending=True,scientific_verdict=None)
(c/'terminal.json').write_bytes((json.dumps(record,indent=2)+'\n').encode());print(json.dumps(record))
