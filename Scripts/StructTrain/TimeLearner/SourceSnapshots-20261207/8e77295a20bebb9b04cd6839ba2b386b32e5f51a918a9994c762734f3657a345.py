from pathlib import Path
import importlib.util,json,sys,unittest
c=Path(sys.argv[1]);phase=sys.argv[2];b=Path('C:/Projects/TimeLearnerWorker')
sys.path.insert(0,str(b/'source-physical-threshold-DATA3-sdk43-win-dg21'));sys.dont_write_bytecode=True
if phase=='after':
    name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study'
    spec=importlib.util.spec_from_file_location(name,c/'candidate.py');module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module)
spec=importlib.util.spec_from_file_location('actual_windows_lifetime_tests',c/'tests.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
with (c/(phase+'-tests.log')).open('x',encoding='utf-8')as log:
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
record=dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),successful=result.wasSuccessful())
(c/(phase+'-checks.json')).write_bytes((json.dumps(record,indent=2)+'\n').encode())
sys.exit(0 if result.wasSuccessful() else 1)
