"""Run the exact published source-module list without neural models."""
import json,os,socket,sys,unittest
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'p7-corpus240-qualification-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)];os.environ['AXONE_READER_SOURCE_ROOT']=str(SOURCE)
protocol=json.loads((SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-parent-corpus-fidelity-v1.json').read_bytes())
modules=protocol['source_test_modules'];assert len(modules)==len(set(modules))and modules
suites=[unittest.defaultTestLoader.loadTestsFromName(name)for name in modules];assert all(s.countTestCases()>0 for s in suites)
suite=unittest.TestSuite(suites);count=suite.countTestCases();result=unittest.TextTestRunner(verbosity=2).run(suite)
value=dict(kind='axone_P7_corpus_source_tests',tests_expected=count,tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),modules=modules,models_executed=False)
Path('source-tests.json').write_text(json.dumps(value,indent=2)+'\n')
raise SystemExit(0 if count==result.testsRun and result.wasSuccessful()and not result.skipped else 1)
