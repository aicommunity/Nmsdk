from pathlib import Path
import importlib.util,json,sys
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;q=json.loads((C/'request.json').read_bytes())
sys.path.insert(0,q['actor'])
import Scripts.StructTrain.TimeLearner
spec=importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.closed_catalogue_reader_run',C/'reader-module.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.run(C/'request.json')
