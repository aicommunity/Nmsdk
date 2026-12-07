from pathlib import Path
import sys,json
sys.dont_write_bytecode=True;sys.path.insert(0,'/home/user/timelearner-refactor/operators/linux-recognition-owner-fr475');from Scripts.StructTrain.TimeLearner.linux_physical_recognition_sequence import source_binding
p=json.loads(Path(sys.argv[1]).read_bytes());p['base']=Path(p['base']);p['output']=Path(p['output'])
try:source_binding(p)
except KeyError as e:
 assert e.args==('job_sha256',);print(json.dumps(dict(expected_legacy_missing_job_failure=True)))
else:raise AssertionError('baseline did not reproduce')
