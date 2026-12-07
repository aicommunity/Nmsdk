from tl_remote_api_20261130 import *
import concurrent.futures
s14=r'''from pathlib import Path
import json,sys
B=Path('C:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-generated-catalogue-20261130'));from Scripts.StructTrain.TimeLearner.runtime import file_record
O=B/'jobs/Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2';rows=json.loads((O/'result.json').read_bytes())['cases'];r=next(x for x in rows if x['case']==dict(topology='Classic',candidates=32));print(json.dumps(dict(source_result=file_record(O/'Classic-cap32-result.json'),row=r,runtime=file_record(B/'jobs/win14-sdk-tl0d-closed-audit-20261130/Console-runtime.json'),owner_files=[str(B/'controls/Win14-NsGen-cap8-cap32-four-full-Train-audits-20261130-r2/owner.json'),str(B/'jobs/win14-nsgen-platform-and-cap32-20261130-r2/owner.json')])) )
'''
s8=r'''from pathlib import Path
import json,sys
B=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(B/'source-large-observation-calibration-20261130'));from Scripts.StructTrain.TimeLearner.runtime import file_record
j='M40-geometry2-Branch-and-roundrobin-Classic-full-audit-Win8-20261130';O=B/'jobs'/j;r=json.loads((O/'stockgen-ns-branch-geometry2-m40-20261130-result.json').read_bytes());print(json.dumps(dict(source_result=file_record(O/'stockgen-ns-branch-geometry2-m40-20261130-result.json'),row=r,runtime=file_record(B/'controls/classic20k-calibration-resume-20261130/native-runtime.json'),owner_files=[str(B/'controls'/j/'owner.json')])) )
'''
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Win14-Classic-cap32-actual-Test-source','14',s14,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe'):'14',e.submit(remote,'Win8-Branch-geometry2-actual-Test-source','8',s8,py='C:/Python313/python.exe'):'8'}
 for f in concurrent.futures.as_completed(fs):
  k=fs[f];r=f.result();print(k,'model',r['row']['model_revision'],'DATA',r['row']['physical_DATA_projection']['output']['sha256'])
