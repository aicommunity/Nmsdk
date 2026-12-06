"""Run metadata policy checks, including two actual owned Windows fixtures."""
import json,os,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b')
SOURCE=C/'technical-queue272-source-qualification-01/source';sys.path[:0]=[str(SOURCE),str(SDK)]
names=('test_peer_main_pipeline_queue','test_peer_main_technical_closure','test_peer_main_queue_successor')
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name)for name in names)
result=unittest.TextTestRunner(verbosity=2).run(suite)
complete=result.wasSuccessful()and result.testsRun==50 and not result.skipped and os.name=='nt'
proof=dict(kind='axone_technical_queue_successor_source_checks',complete=complete,models_executed=False,
    tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
    actual_Windows_fence_fixtures=2 if complete else 0)
(Path.cwd()/'tests.json').write_text(json.dumps(proof,indent=2)+'\n')
raise SystemExit(0 if complete else 1)
