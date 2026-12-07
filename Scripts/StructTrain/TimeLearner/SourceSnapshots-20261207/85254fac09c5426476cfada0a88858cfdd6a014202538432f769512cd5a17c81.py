from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');s=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();out=b/'controls/classic-policy4-analysis-archive-dk4';assert not out.exists();out.mkdir();files={}
for name in ('classic-policy4-primary-audit-dj4','terminal-search-summary9-proof-dj14','classic-policy4-primary-audit-dj2','terminal-search-summary9-proof-dj11'):
 c=b/'controls'/name
 for owner in ('owner.json','supervisor-owner.json','process/owned-process.json'):
  p=c/owner
  if p.is_file():assert not live(api,k,json.loads(p.read_bytes())),str(p)
 assert any((c/n).is_file()for n in ('terminal.json','exception.json','supervisor-exception.json')),name
 for p in c.rglob('*'):
  assert not p.is_symlink()and not p.is_junction()
  if not p.is_file():continue
  rel=p.relative_to(c)
  if rel.parts[0]in('restored','input'):continue
  files[name+'/'+rel.as_posix()]=p
c=b/'controls/classic-policy4-primary-audit-dj4';t=json.loads((c/'terminal.json').read_bytes());assert t['analysis']['full_primary_training_audit']and t['all_processes_closed']
proof=json.loads((b/'controls/terminal-search-summary9-proof-dj14/terminal.json').read_bytes());assert proof['tests']['testsRun']==10 and proof['tests']['successful']
source=dict(kind='policy4_original_primary_retained_separately',schema_version=1,primary_sha256='9b0d2cc5a3e0ddaae32c06515f1555334ef04f66c2e749cb631b6837d16fdf2d',primary_bytes=36518700,bundle_sha256='94d518da65d0504da0367df7f10325c4be707f0a3457f841acfa7883f3a88002',members=1523,expanded_bytes=2367900765)
(out/'original-primary.json').write_bytes((json.dumps(source,indent=2)+'\n').encode());files['original-primary.json']=out/'original-primary.json'
package=create_native_bundle(files,out/'package',dictionary_bytes=32*1024**2,deduplicate_content=True)
r=dict(kind='timelearner_closed_policy4_analysis_archive_prepared',schema_version=1,observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),members=len(files),expanded_bytes=package['expanded_bytes'],primary=file_record(out/'package/primary.tar.xz'),bundle=file_record(out/'package/bundle.json'),source_owners_closed=True,full_primary_audit_completed=True,tests=proof['tests'],native_experiments_started=0,source_data_deleted=False,scientific_verdict=None)
(out/'terminal.json').write_bytes((json.dumps(r,indent=2)+'\n').encode());print(json.dumps(r))
