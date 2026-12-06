"""Run286 Python contracts and inspect the actual incomplete P6 boundary."""
import json,os,socket,sys,unittest
from pathlib import Path
from unittest.mock import patch
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'authority-handoff251-qualification-03/source';SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689')
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE),str(SDK)];os.environ['AXONE_READER_SOURCE_ROOT']=str(SOURCE)
import distributed_main_completion as c
modules=json.loads((SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P7-parent-corpus-fidelity-v1.json').read_bytes())['source_test_modules']+[
    'test_robustness_retained_integration','test_robustness_native_group','test_queue_authority_handoff','test_pipeline_authority_handoff']
suite=unittest.defaultTestLoader.loadTestsFromNames(modules);assert suite.countTestCases()==286
result=unittest.TextTestRunner(verbosity=2).run(suite)
state=dict(kind='axone_P7_authority_handoff_Python_source_tests',tests_expected=286,tests_run=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False,
    actual_successor_provenance_checked=False,actual_incomplete_P6_gate_rejected=False)
def save():Path('source-tests.json').write_text(json.dumps(state,indent=2)+'\n')
save();assert result.testsRun==286 and result.wasSuccessful()and not result.skipped
queue=c.read(c.CTL/c.QUEUE_CONTROL);state['actual_authority_evidence_records']=c.authority_evidence(queue);state['actual_successor_provenance_checked']=True;save()
with patch.object(c,'pointer')as pointer:
    try:c.handoff(Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),__import__('test_robustness_distributed_handoff').reference(),None,None)
    except ValueError as exc:assert str(exc)=='distributed_main_completion_full_main_queue_not_closed'
    else:raise AssertionError('unclosed real P6 did not block the shape fixture')
    pointer.assert_not_called()
state['actual_incomplete_P6_gate_rejected']=True;save()
