from pathlib import Path
import sys,os,json,time,faulthandler,unittest
sys.dont_write_bytecode=True
A,fixture,M=sys.argv[1:];M=Path(M);sys.path.insert(0,A);os.environ['TIMELEARNER_ITI_SOURCE']=fixture
progress=(M/'test-progress.txt').open('x',encoding='utf8',buffering=1);stacks=(M/'test-stacks.txt').open('x',encoding='utf8',buffering=1);faulthandler.dump_traceback_later(30,repeat=True,file=stacks)
class Result(unittest.TextTestResult):
 def startTest(self,test):self.started=time.monotonic();super().startTest(test);progress.flush()
 def stopTest(self,test):progress.write(' duration_seconds='+str(time.monotonic()-self.started)+'\n');progress.flush();super().stopTest(test)
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in ['Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_iti_design','Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_order_design']);r=unittest.TextTestRunner(stream=progress,verbosity=2,resultclass=Result).run(suite);faulthandler.cancel_dump_traceback_later();value=dict(testsRun=r.testsRun,skipped=len(r.skipped),failures=len(r.failures),errors=len(r.errors),progress_file=str(M/'test-progress.txt'),stack_sample_file=str(M/'test-stacks.txt'));print(json.dumps(value));sys.exit(0 if r.testsRun==15 and not r.skipped and not r.failures and not r.errors else 1)
