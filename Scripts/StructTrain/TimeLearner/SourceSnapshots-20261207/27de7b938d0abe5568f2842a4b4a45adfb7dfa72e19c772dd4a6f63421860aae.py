from pathlib import Path
import sys,json,traceback,importlib.util
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent
log=(C/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=log
try:
 q=json.loads((C/'request.json').read_bytes());sys.path.insert(0,q['actor'])
 spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_core_reader_selected',C/'worker.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.run(C/'request.json')
except BaseException as e:
 (C/'bootstrap-failure.json').write_text(json.dumps(dict(reason=repr(e),traceback=traceback.format_exc()),indent=2)+chr(10),'utf8');raise
