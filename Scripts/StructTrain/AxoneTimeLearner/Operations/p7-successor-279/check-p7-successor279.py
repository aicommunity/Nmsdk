"""Source tests against a captured live lineage, never a scientific execution."""
import argparse,json,os,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);a=p.parse_args()
SOURCE=a.source
sys.path[:0]=[str(SOURCE/'Scripts/StructTrain/AxoneTimeLearner'),str(SOURCE)]
os.environ['AXONE_READER_SOURCE_ROOT']=str(SOURCE)
os.environ['AXONE_P7_PROVENANCE_FIXTURE']=str(a.fixture)
MODULES=('test_queue_authority_handoff','test_pipeline_authority_handoff','test_distributed_main_completion',
    'test_robustness_distributed_handoff','test_robustness_native_contract','test_technical_queue_provenance')
suite=unittest.TestSuite();counts={}
for name in MODULES:
    selected=unittest.defaultTestLoader.loadTestsFromName(name);counts[name]=selected.countTestCases();suite.addTests(selected)
result=unittest.TextTestRunner(verbosity=2).run(suite)
proof=dict(kind='axone_P7_successor279_source_checks',complete=result.wasSuccessful()and not result.skipped,
    tests_run=result.testsRun,modules=counts,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
    models_executed=False,scientific_matrix_complete=False,P7_scientific_admitted=False)
(Path.cwd()/'checks.json').write_text(json.dumps(proof,indent=2)+'\n')
raise SystemExit(0 if proof['complete']else 1)
