from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import sys,json,datetime,subprocess
B=Path('D:/Projects/TimeLearnerWorker');C=B/'controls/branch-ns-cpair-full-audit-cohort-win8-20261201';O=B/'jobs'/C.name;sys.path.insert(0,str(B/'source-report-cache-timing-4188fa7749db-20261201'))
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,task,live
api,k=_kernel();files={str(p.relative_to(B)):json.loads(p.read_bytes())for p in [C/'failure.json',C/'startup-failure.json',O/'failure.json',O/'terminal.json']+list(O.glob('*/terminal.json'))+list(O.glob('*/failure.json'))if p.is_file()}
peaks={str(p.relative_to(B)):json.loads(p.read_bytes())for p in(B/'jobs/branch-ns-asymrm-C1nF-Cquarter-cold-pair-win8-20261201').glob('*/train/process/limits-after.json')}
print(json.dumps(dict(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+C.name),owner=json.loads((C/'owner.json').read_bytes())if(C/'owner.json').exists()else None,files=files,completed_Native_job_limits=peaks)))
'''
print(json.dumps(remote('Win8-audit-cohort-and-Native-peaks-20261201','8',s,py='C:/Python313/python.exe -X utf8'),ensure_ascii=False))
