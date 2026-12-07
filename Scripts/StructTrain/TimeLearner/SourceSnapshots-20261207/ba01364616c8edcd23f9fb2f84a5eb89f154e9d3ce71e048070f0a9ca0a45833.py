from pathlib import Path
import os,sys,unittest,json,faulthandler,time,resource
sys.dont_write_bytecode=True
A,fixture,M,name=sys.argv[1:];M=Path(M);sys.path.insert(0,A);os.environ['TIMELEARNER_ITI_SOURCE']=fixture
fatal=(M/'fatal-python.txt').open('x',encoding='utf8');faulthandler.enable(file=fatal)
with(M/'unittest-progress.txt').open('x',encoding='utf8',buffering=1)as progress:
 suite=unittest.defaultTestLoader.loadTestsFromName(name);result=unittest.TextTestRunner(stream=progress,verbosity=2).run(suite)
value=dict(test=name,testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),maximum_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,python=sys.version,executable=sys.executable)
with(M/'result.json').open('x')as f:json.dump(value,f,indent=2)
sys.exit(0 if result.testsRun==1 and not result.skipped and not result.errors and not result.failures else 1)
