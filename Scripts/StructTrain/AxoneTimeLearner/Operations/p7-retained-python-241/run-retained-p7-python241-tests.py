"""Pure Python integration tests plus the actual still-closed P6 boundary."""
import json,os,socket,sys,unittest
from pathlib import Path
from unittest.mock import patch
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'p7-retained-python241-qualification-01/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)];os.environ['AXONE_READER_SOURCE_ROOT']=str(SOURCE)
import distributed_main_completion as c
import retained_p7_parent as p
from test_retained_p7_parent import declaration
modules=json.loads((SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-parent-corpus-fidelity-v1.json').read_bytes())['source_test_modules']+['test_robustness_retained_integration']
suite=unittest.defaultTestLoader.loadTestsFromNames(modules);assert suite.countTestCases()==212
result=unittest.TextTestRunner(verbosity=2).run(suite)
state=dict(kind='axone_retained_P7_Python_source_tests',tests_expected=212,tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False,actual_incomplete_P6_gate_rejected=False)
Path('source-tests.json').write_text(json.dumps(state,indent=2)+'\n')
assert result.testsRun==212 and result.wasSuccessful()and not result.skipped
# The shape fixture is only in memory. The actual owner gate must reject it
# before any nonexistent catalog pointer or Native parent can be accessed.
with patch.object(c,'pointer')as pointer:
    try:p.admit(Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),declaration(),{},None,None)
    except ValueError as exc:assert str(exc)=='distributed_main_completion_full_main_queue_not_closed'
    else:raise AssertionError('unclosed real P6 did not block the shape fixture')
    pointer.assert_not_called()
state['actual_incomplete_P6_gate_rejected']=True;Path('source-tests.json').write_text(json.dumps(state,indent=2)+'\n')
