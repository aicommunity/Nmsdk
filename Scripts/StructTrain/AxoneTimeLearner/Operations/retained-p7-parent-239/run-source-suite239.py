"""Run the declared58 source tests; fixtures never become Native evidence."""
import os,socket,sys,unittest
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060';sys.dont_write_bytecode=True
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\20be1689');OWN=Path(r'C:\Projects\nmsdk-axone-control\retained-p7-parent239-source-01')
sys.path[:0]=[str(OWN),str(SDK/'Scripts/StructTrain/AxoneTimeLearner'),str(SDK)];os.environ['AXONE_READER_SOURCE_ROOT']=str(SDK)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_distributed_main_completion','test_robustness_compute_guard','test_robustness_distributed_handoff','test_retained_p7_parent'])
assert suite.countTestCases()==58
result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.testsRun==58 and result.wasSuccessful()and not result.skipped else 1)
