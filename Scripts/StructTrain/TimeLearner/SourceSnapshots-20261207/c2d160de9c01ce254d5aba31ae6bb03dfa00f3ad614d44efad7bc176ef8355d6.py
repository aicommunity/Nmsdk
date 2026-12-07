from pathlib import Path
import sys,json,hashlib,importlib.util,traceback
sys.dont_write_bytecode=True;C=Path(sys.argv[1]).resolve(strict=True).parent;q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
try:
 for name,digest in q['assets'].items():
  if hashlib.sha256((C/name).read_bytes()).hexdigest()!=digest:raise ValueError('runtime_pair_asset_changed:'+name)
 def module(name,path):
  if name in sys.modules:raise ValueError('runtime_pair_module_already_imported:'+name)
  spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 module('Scripts.StructTrain.TimeLearner.generated_metadata',C/'generated_metadata.py')
 impl=module('Scripts.StructTrain.TimeLearner.linux_frozen_runtime_pair',C/'linux_frozen_runtime_pair.py')
 impl.run(C/'request.json')
except BaseException as e:
 p=C/'startup-or-operation-failure.json'
 if not p.exists():p.write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc(),no_automatic_Native_retry=True),indent=2)+'\n','utf8')
 raise
