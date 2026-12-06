"""Run exact source tests, not the declared eighty physical cases."""
import argparse,json,os,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);a=p.parse_args();SOURCE=a.source
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE)]
os.environ['AXONE_READER_SOURCE_ROOT']=str(SOURCE)
suite=unittest.defaultTestLoader.loadTestsFromName('test_shared_m4_physical_source');result=unittest.TextTestRunner(verbosity=2).run(suite)
proof=dict(kind='axone_shared_m4_source_checks',complete=result.wasSuccessful()and result.testsRun==14 and not result.skipped,
    tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False)
(Path.cwd()/'checks.json').write_text(json.dumps(proof,indent=2)+'\n');raise SystemExit(0 if proof['complete']else 1)
