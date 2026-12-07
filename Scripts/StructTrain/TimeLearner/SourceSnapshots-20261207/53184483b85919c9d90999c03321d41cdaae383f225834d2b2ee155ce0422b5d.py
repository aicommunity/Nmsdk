from pathlib import Path
import os,sys,json,ast,hashlib
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
j='Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r8';old=T/'Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r6-controls';D=T/(j+'-controls');assert not D.exists();D.mkdir();w=(old/'worker.py').read_text('utf8');needle="v=json.loads((P/'tests.stdout.txt').read_bytes());write(P/'tests.json',v);require(process.returncode==0 and v['testsRun']==15"
assert w.count(needle)==1
w=w.replace(needle,"write(P/'test-process-result.json',dict(returncode=process.returncode,wall_seconds=time.monotonic()-started,stdout_bytes=(P/'tests.stdout.txt').stat().st_size,stderr_bytes=(P/'tests.stderr.txt').stat().st_size));require(process.returncode==0,'actual_source_test_process_failed_see_durable_exit_and_per_test_result');v=json.loads((P/'tests.stdout.txt').read_bytes());write(P/'tests.json',v);require(v['testsRun']==15")
needle="require(file_record(C/'worker.py')['sha256']==q['worker_sha256'] and file_record(C/'balanced-worker.py')['sha256']==q['balanced_worker_sha256'] and file_record(C/'test-gate.py')['sha256']==q['test_gate_sha256'],'control_bytes_changed')";assert w.count(needle)==1;w=w.replace(needle,needle+"\nrequire(file_record(C/'test-one.py')['sha256']==q['test_one_sha256'],'isolated_test_worker_changed')")
(D/'worker.py').write_text(w,'utf8');(D/'balanced-worker.py').write_bytes((old/'balanced-worker.py').read_bytes())
one=r'''from pathlib import Path
import os,sys,unittest,json,faulthandler,time,resource
sys.dont_write_bytecode=True
A,fixture,M,name=sys.argv[1:];M=Path(M);sys.path.insert(0,A);os.environ['TIMELEARNER_ITI_SOURCE']=fixture
fatal=(M/'fatal-python.txt').open('x',encoding='utf8');faulthandler.enable(file=fatal)
with(M/'unittest-progress.txt').open('x',encoding='utf8',buffering=1)as progress:
 suite=unittest.defaultTestLoader.loadTestsFromName(name);result=unittest.TextTestRunner(stream=progress,verbosity=2).run(suite)
value=dict(test=name,testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),maximum_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,python=sys.version,executable=sys.executable)
with(M/'result.json').open('x')as f:json.dump(value,f,indent=2)
sys.exit(0 if result.testsRun==1 and not result.skipped and not result.errors and not result.failures else 1)
'''
gate=r'''from pathlib import Path
import sys,os,unittest,json,time,subprocess
sys.dont_write_bytecode=True
A,fixture,M=sys.argv[1:];M=Path(M);C=Path(__file__).resolve().parent;sys.path.insert(0,A);os.environ['TIMELEARNER_ITI_SOURCE']=fixture
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n)for n in['Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_iti_design','Scripts.StructTrain.TimeLearner.tests.test_frozen_physical_order_design'])
def tests(value):
 for item in value:
  if isinstance(item,unittest.TestSuite):yield from tests(item)
  else:yield item.id()
names=list(tests(suite));assert len(names)==15 and len(set(names))==15
with(M/'declared-test-names.json').open('x')as f:json.dump(names,f,indent=2)
rows=[]
with(M/'test-progress.txt').open('x',encoding='utf8',buffering=1)as progress:
 for index,name in enumerate(names):
  output=M/('case-'+str(index));output.mkdir();started=time.monotonic();progress.write('START '+name+'\n')
  with(output/'stdout.txt').open('x')as stdout,(output/'stderr.txt').open('x')as stderr:
   p=subprocess.run([sys.executable,'-B',str(C/'test-one.py'),A,fixture,str(output),name],stdout=stdout,stderr=stderr)
  row=dict(test=name,returncode=p.returncode,wall_seconds=time.monotonic()-started)
  with(output/'process-result.json').open('x')as f:json.dump(row,f,indent=2)
  progress.write('EXIT '+json.dumps(row)+'\n')
  if p.returncode:raise RuntimeError('isolated_actual_source_test_failed:'+name+':'+str(p.returncode))
  result=json.loads((output/'result.json').read_bytes());assert result['testsRun']==1 and result['skipped']==result['errors']==result['failures']==0;rows.append(result)
value=dict(testsRun=sum(r['testsRun']for r in rows),skipped=sum(r['skipped']for r in rows),errors=sum(r['errors']for r in rows),failures=sum(r['failures']for r in rows),tests=rows,isolated_process_per_test=True,actual_source_fixture=True,periodic_traceback_signal_not_used=True);print(json.dumps(value))
'''
(D/'test-one.py').write_text(one,'utf8');(D/'test-gate.py').write_text(gate,'utf8');q=json.loads((old/'request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),test_gate_sha256=hashlib.sha256((D/'test-gate.py').read_bytes()).hexdigest(),test_one_sha256=hashlib.sha256((D/'test-one.py').read_bytes()).hexdigest(),supersedes_unstarted_control=dict(job_id='Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r6',control_commit='7bbffc5e4016d541632d1016c38239f68d6f2782',failure_sha256='e9164c3b72ca234ed7879a78122d6050a6d946bad70c4448e8cac47f74174799',reason='Kernel journal confirms CPython 3.10 segfault after three passed tests, before any Native calls; cause unresolved. Keep all 15 real 68 MB source tests unchanged. Run each in a fresh process, record returncode and RSS durably, enable fatal traceback without periodic timer signals. Do not mask an empty child report with JSON parsing.'))
q['prior_supersession'].append(dict(job_id='Elder-ClassicRs-candidate-predecessor-balanced-short-pair-20261201-r7',control_commit='90c9da5ac773a6976de48b288bc07568d2f44f01',reason='Stopped before test outputs or Native on original disk admission. Only a redundant local 10.3 MB proof bundle was removed after exact canonical object verification. The original 2 GiB floor and 64 MiB reservation remain.'))
for p in D.glob('*.py'):ast.parse(p.read_bytes(),feature_version=(3,10))
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');print(json.dumps(control_dispatch('11',q['base'],j,D,memory=12*1024**3,wall=240000),indent=2))
