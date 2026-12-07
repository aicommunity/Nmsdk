from tl_remote_api_20261130 import *
import concurrent.futures
s=r'''from pathlib import Path
import json,subprocess,sys
B=Path(BASE);A=B/'operators/count-C-factor-87cb3f4e-20261130';O=B/'readbacks/COn-count-runner-tests-20261130';assert not O.exists();O.mkdir();sys.path.insert(0,str(A));from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
before=_source_snapshot(A,'87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2')
with(O/'stdout.txt').open('xb')as out,(O/'stderr.txt').open('xb')as err:r=subprocess.run(['/usr/bin/python3','-B','-m','unittest','-v','Scripts.StructTrain.TimeLearner.tests.test_capacitance_training','Scripts.StructTrain.TimeLearner.tests.test_linux_count_training_traversal','Scripts.StructTrain.TimeLearner.tests.test_linux_count_training_resources'],cwd=A,stdout=out,stderr=err,timeout=180)
assert _source_snapshot(A,'87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2')==before;q=dict(returncode=r.returncode,stderr=(O/'stderr.txt').read_text()[-7000:]);(O/'result.json').write_text(json.dumps(q,indent=2));print(json.dumps(q))
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'COn-count-runner-tests-'+ip,ip,s.replace('BASE',repr(b)),timeout=195):ip for ip,b in [('12','/home/user/Nmsdk-experiments'),('17','/media/user/Data/TimeLearnerRefactor')]}
 for f in concurrent.futures.as_completed(fs):
  try:v=f.result();print(fs[f],v['returncode'],v['stderr'][-500:])
  except BaseException as ex:print(fs[f],str(ex))
