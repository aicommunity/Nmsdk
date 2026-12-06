"""Check partial-analysis policy; never instantiate a neuron or generator."""
import json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
sys.path[:0]=[str(C/'noncontiguous273-source-qualification-01/source'),str(SDK)]
suite=unittest.defaultTestLoader.loadTestsFromName('test_noncontiguous_main_evaluation_audit')
result=unittest.TextTestRunner(verbosity=2).run(suite)
complete=result.wasSuccessful()and result.testsRun==30 and not result.skipped
proof=dict(kind='axone_noncontiguous273_source_tests',complete=complete,tests_run=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False,
    actual_original_rejected_bytes_checked=complete,original_prefix_policy_unchanged=complete)
(Path.cwd()/'tests.json').write_text(json.dumps(proof,indent=2)+'\n')
raise SystemExit(0 if complete else 1)
