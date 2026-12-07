from pathlib import Path
import json,os,sys,unittest
sys.dont_write_bytecode=True

def main():
 q=json.loads(Path(sys.argv[1]).read_bytes());sys.path.insert(0,q['actor']);os.chdir(q['actor']);os.environ['PYTHONPATH']=q['actor'];os.environ['PYTHONDONTWRITEBYTECODE']='1';p=Path(q['output'])
 os.environ['TIMELEARNER_MANAGED_RESERVATION_OUTPUT']=str(p/'managed-fixtures')
 os.environ['TIMELEARNER_TEST_CONTROLLER_DIRECTORY']=str(p/'process/contained')
 os.environ['TIMELEARNER_LEGACY_RESERVATIONS_SOURCE']=q['legacy_source']
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 before=_source_snapshot(Path(q['actor']),q['actor_commit'])
 modules=['test_external_disk_reservations','test_resource_reservations','test_existing_reservations','test_resource_budgets','test_managed_unit_reservations','test_git_source_projection']
 suite=unittest.defaultTestLoader.loadTestsFromNames(['Scripts.StructTrain.TimeLearner.tests.'+n for n in modules])
 with(p/'unittest.log').open('x',encoding='utf8')as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
 row=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),modules=modules,real_separate_filesystems=True,actual_contained_controller=True)
 (p/'tests.json').write_bytes((json.dumps(row,indent=2)+'\n').encode());assert result.testsRun>=46 and not result.skipped and not result.errors and not result.failures
 assert _source_snapshot(Path(q['actor']),q['actor_commit'])==before

if __name__=='__main__':main()
