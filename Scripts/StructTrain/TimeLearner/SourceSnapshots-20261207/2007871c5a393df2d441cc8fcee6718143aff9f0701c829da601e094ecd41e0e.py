from pathlib import Path
import sys,json,tarfile,hashlib,os
b=Path('/home/user/timelearner-refactor');source=b/'source-retained-stopped-export-audit-a1';sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
from Scripts.StructTrain.TimeLearner.collector_provenance import frozen_digest
j=b/'readbacks/s05-retained-stopped-export-audit-elder-a2';assert inspect(j/'process/contained')['all_processes_closed'];assert json.loads((j/'worker/terminal.json').read_bytes())['operation_passed'];validation=json.loads((j/'worker/validation/result.json').read_bytes());assert validation['executed_tests']==1 and validation['assertion_status']=='passed' and not any(validation[k] for k in ('failures','errors','skipped'))
for stem in ('tool-source','validation-source','fixtures'):assert json.loads((j/'worker'/(stem+'-before.json')).read_bytes())==json.loads((j/'worker'/(stem+'-after.json')).read_bytes())
report=j/'worker/tmp/retained-stopped-export-audit.json';v=json.loads(report.read_bytes());a=v['data_audit'];assert a['package_digest_verified'] and a['native_import_verified'] is False and a['native_execution_verified'] is False and a['evaluation_verdict'] is None
out=b/'operations/retained-stopped-export-audit-publication-a2-20261118';out.mkdir(parents=True,exist_ok=False);operator=sys.stdin.buffer.read(65537);assert 0<len(operator)<=65536;(out/'publisher.py').write_bytes(operator)
files={'publisher/producer.py':out/'publisher.py'}
for label,root in [('audit-job',j),('controls',b/'requests/retained-stopped-export-audit-a2')]:
 for folder,children,names in os.walk(root,followlinks=False):
  children[:]=[n for n in children if n!='.git']
  for n in names:
   f=Path(folder)/n;assert f.is_file() and not f.is_symlink();files[label+'/'+f.relative_to(root).as_posix()]=f
inventory={n:{k:frozen_digest(f,64*1024**2)[k] for k in ('bytes','sha256')} for n,f in files.items()};assert sum(v['bytes'] for v in inventory.values())<64*1024**2
archive=out/'primary.tar.gz'
with tarfile.open(archive,'x:gz') as tar:
 for n,f in sorted(files.items()):tar.add(f,arcname=n,recursive=False)
with tarfile.open(archive,'r:gz') as tar:
 assert set(tar.getnames())==set(inventory)
 for m in tar:
  raw=tar.extractfile(m).read();assert {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}==inventory[m.name]
ar=Path('/mnt/nmsdk-structtrain-archive');primary=store(archive,ar);resolve(primary,ar);report_ref=store(report,ar);resolve(report_ref,ar)
r=dict(kind='timelearner_retained_stopped_model_DATA_audit_publication',schema_version=1,original_job='s10-single-complete-sweep-branch-elder-a3',original_failure='owned_native_disk_budget',original_outcome_unchanged=True,audit_job=j.name,reader_root='926dc94f4154be30546181ed55ede16f40349103',controls='135b3170d0714cd6232ec9bace914df1a3e2ca92',primary=primary,full_DATA_audit=report_ref,files=len(inventory),data_audit_passed=True,tests=1,failures=0,errors=0,skips=0,summary_checked=a['summary_checked'],model_revision=v['model_revision'],parameters=v['parameters'],training_outcome=v['training_outcome'],training_reason=v['training_reason'],logical_groups=a['logical_groups'],native_probes=a['native_probes'],sampled_frames=a['sampled_frames'],certificate=None,native_import_verified=False,classification_assessed=False,scientific_verdict=None)
catalog=ar/'experiments/2026-11-18/single-complete-sweep-branch/retained-model-data-audit-a2.json';assert not catalog.exists();catalog.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(dict(catalog=str(catalog.relative_to(ar)),record=r)))
