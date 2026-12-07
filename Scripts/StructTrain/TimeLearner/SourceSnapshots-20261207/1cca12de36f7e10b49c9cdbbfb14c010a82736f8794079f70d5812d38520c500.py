from pathlib import Path
import sys,json,hashlib,importlib.util
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes());sys.dont_write_bytecode=True;sys.path.insert(0,q['actor'])
import Scripts.StructTrain.TimeLearner
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.profile_cold_scientific',C/'controller.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.run(C/'request.json')
