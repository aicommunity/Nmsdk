from pathlib import Path
import sys,os,json,hashlib,importlib.util,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve().parent;q=json.loads((C/'request.json').read_bytes());A=Path(q['actor']);sys.path.insert(0,str(A))
try:
 for name,digest in q['assets'].items():assert hashlib.sha256((C/name).read_bytes()).hexdigest()==digest
 def module(name,path):
  assert name not in sys.modules;spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.external_archive',C/'external_archive.py')
 module('Scripts.StructTrain.TimeLearner.closed_primary_bundle',C/'closed_primary_bundle.py')
 m=module('Scripts.StructTrain.TimeLearner.linux_closed_cadence_data2_archive',C/'linux_closed_cadence_data2_archive.py');m.run(C/'request.json')
except BaseException as e:
 p=C/'startup-or-operation-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),new_Native_calls=0),indent=2)+'\n')
 raise
