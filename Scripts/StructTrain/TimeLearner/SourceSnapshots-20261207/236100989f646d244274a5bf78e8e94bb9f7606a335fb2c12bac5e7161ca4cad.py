from pathlib import Path
import json,shutil,traceback
b=Path('C:/Projects/TimeLearnerWorker')
try:
 rows=[]
 for p in (b/'controls').glob('*/specification.json'):
  r=json.loads(p.read_bytes())
  if r.get('kind')not in ('timelearner_matched_count_training','timelearner_count_two_sweep_training'):continue
  original=r.get('original_job',{});path=Path(original.get('path',''));summary=None
  if path.is_file():
   j=json.loads(path.read_bytes());c=j.get('configuration',{});model=c.get('model',{});summary=dict(branch=model.get('branch'),normalization=model.get('normalization'),inputs=len(model.get('inputs',[])),source_search=c.get('search'),max_wall=c.get('maximum_wall_seconds'))
  rows.append(dict(controls=str(p.parent),kind=r['kind'],run_id=r.get('run_id'),python_source=r.get('python_source'),python_root=r.get('python_root'),sdk_source=r.get('sdk_source'),original_job=original,summary=summary))
 print(json.dumps(dict(kind='timelearner_existing_Windows_count_training_source_inventory',controls=rows,free_bytes=shutil.disk_usage(b).free,new_training_performed=False)))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
