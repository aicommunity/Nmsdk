from pathlib import Path
import sys,json,hashlib,importlib.util,traceback
sys.dont_write_bytecode=True;C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
try:
 from Scripts.StructTrain.TimeLearner.runtime import file_record
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
 api,k=_kernel();before=q['predecessor'];p=Path(before['owner']['path'])
 if file_record(p)!=before['owner']:raise ValueError('quarter20k_predecessor_owner_changed')
 owner=json.loads(p.read_bytes());terminal=json.loads(Path(before['terminal']).read_bytes());state=task(before['task'])
 if live(api,k,owner)or state['instances']!=0 or terminal['execution']!='completed'or terminal['completed_cases']!=32 or not terminal['all_Native_groups_closed']:raise ValueError('quarter20k_predecessor_not_closed')
 for name,digest in q['assets'].items():
  if hashlib.sha256((C/name).read_bytes()).hexdigest()!=digest:raise ValueError('quarter20k_asset_changed:'+name)
 spec=importlib.util.spec_from_file_location('bound_quarter20k_cold_worker',C/'implementation.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.run(C)
except BaseException as e:
 p=C/'startup-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True),indent=2)+'\n','utf8')
 raise
