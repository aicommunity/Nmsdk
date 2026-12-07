from pathlib import Path
import json, os, sys, unittest

actor, controls, fixtures, output = map(Path, sys.argv[1:])
sys.dont_write_bytecode = True
sys.path.insert(0, str(actor))
declaration = json.loads((controls/'declaration.json').read_bytes())
os.environ['TIMELEARNER_MIGRATION_CLI_CONTROLS'] = str(controls)
os.environ['TMPDIR'] = str(output/'cli')
(output/'cli').mkdir()
for name, variable in declaration['repository_fixtures'].items():
    os.environ[variable] = str(fixtures/name)
os.environ['GIT_NO_LAZY_FETCH'] = '1'
os.environ['GIT_OPTIONAL_LOCKS'] = '0'
os.environ['GIT_TRACE2_EVENT'] = str(output/'git-read-trace.jsonl')
suite = unittest.defaultTestLoader.loadTestsFromName(
    'Scripts.StructTrain.TimeLearner.tests.test_current_script_migration_cli')
result = unittest.TextTestRunner(verbosity=2).run(suite)
proof = dict(testsRun=result.testsRun, skipped=len(result.skipped), errors=len(result.errors),
             failures=len(result.failures), expected_source_records=declaration['expected_source_records'],
             historical_scripts_executed=False, new_Native_calls=0)
(output/'tests.json').write_text(json.dumps(proof, indent=2)+'\n', 'utf8')
if result.testsRun != 1 or result.skipped or result.errors or result.failures:
    raise RuntimeError('restored_declared_production_CLI_test_failed:'+str(proof))
