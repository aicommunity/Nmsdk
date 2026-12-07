from pathlib import Path
import datetime,json,sys
b=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-two-sweep-recognition-worker-win-aq6'));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import task
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tasks={},files={})
for name in ('windows-branch-count-two-sweeps-g2','windows-two-sweep-primary-audit-ad4','windows-two-sweep-recognition-aq7'):
 try:r['tasks'][name]=task('TimeLearner-'+name)
 except Exception as e:r['tasks'][name]=dict(observation_error=str(e))
for path in ('jobs/windows-branch-count-two-sweeps-g2/terminal.json','jobs/windows-branch-count-two-sweeps-g2/train/process-result.json','jobs/windows-branch-count-two-sweeps-g2/train/native/execution.json','jobs/windows-two-sweep-primary-audit-ad4/terminal.json','jobs/windows-two-sweep-primary-audit-ad4/validation/result.json','jobs/windows-two-sweep-primary-audit-ad4/tmp/two-sweep-count-training-audit.json','controls/windows-two-sweep-primary-audit-ad4/terminal.json','jobs/windows-two-sweep-recognition-aq7/exception.json'):
 p=b/path
 if p.is_file()and p.stat().st_size<512000:
  v=json.loads(p.read_bytes())
  if 'native/execution.json'in path:r['files'][path]=dict(scalars={k:x for k,x in v.items()if x is None or type(x)in(str,int,float,bool)},native_execution_counts=v.get('native_execution_counts'))
  elif path.endswith('two-sweep-count-training-audit.json'):r['files'][path]=dict(kind=v['kind'],schema_version=v['schema_version'],source_package_full_decodes=v['source_package_full_decodes'],consumed_job_sha256=v['consumed_job_sha256'],source_package=v['source_package'],training_outcome=v['full_primary_audit']['training_outcome'],completed_boundary=v['full_primary_audit']['completed_boundary'],full_primary_keys=list(v['full_primary_audit']))
  else:r['files'][path]=v
print(json.dumps(r,allow_nan=False))
