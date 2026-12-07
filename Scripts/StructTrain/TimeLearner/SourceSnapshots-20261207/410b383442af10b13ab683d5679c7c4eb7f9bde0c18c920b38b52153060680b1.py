from pathlib import Path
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
