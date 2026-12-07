from pathlib import Path
import sys,json,traceback,os,subprocess
B=Path('C:/Projects/TimeLearnerWorker');O=B/'jobs/win14-bootstrap-token-audit-20261202';O.mkdir();A=B/'source-generated-catalogue-20261130';sys.path.insert(0,str(A));r={}
try:
 from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
 from Scripts.StructTrain.TimeLearner.runtime import source_closure
 _source_snapshot(A,'7776d4a8a2e58e99725c81d5bd14d1cb97775cd3');r['actor']='passed'
 source_closure(B/'source-portable-replay-fr1066');r['old_sdk']='passed'
except BaseException as e:r['error']=repr(e);r['traceback']=traceback.format_exc()
(O/'result.json').write_text(json.dumps(r,indent=2),'utf8')
