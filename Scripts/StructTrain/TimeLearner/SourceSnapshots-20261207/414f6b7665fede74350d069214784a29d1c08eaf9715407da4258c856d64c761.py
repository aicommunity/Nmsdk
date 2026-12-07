import io,json,os,sys,unittest
sys.dont_write_bytecode=True
A,fixture=sys.argv[1:];sys.path.insert(0,A);os.environ['TIMELEARNER_ITI_SOURCE']=fixture
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in ['Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_iti_design','Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_order_design']);log=io.StringIO();r=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);value=dict(testsRun=r.testsRun,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),log=log.getvalue());print(json.dumps(value));sys.exit(0 if r.testsRun==15 and not r.skipped and not r.failures and not r.errors else 1)
