from pathlib import Path
import json,os,sys
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s='''from pathlib import Path
import json,sys,subprocess,shutil
B=Path('/home/user/Nmsdk-experiments');J='classic-ns-tau-cquarter-cadence32-worker4-20261201';S=B/'readbacks'/J;C=B/'requests'/J
sys.path.insert(0,str(B/'operators/publication-LT-67050207245b-20261201'))
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
q=json.loads((C/'request.json').read_bytes());t=json.loads((S/'terminal.json').read_bytes());groups=sorted(p.parent for p in S.rglob('owned-unit.json'))
print(json.dumps(dict(source=str(S),request=file_record(C/'request.json'),source_control_commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip(),request_keys=list(q),request_brief={k:v for k,v in q.items()if k in ('kind','schema_version','model_revision','threshold','unit','source_training_outcome','base','job_id','maximum_output_bytes','runtime','runtime_manifest')},terminal=file_record(S/'terminal.json'),terminal_brief={k:v for k,v in t.items()if k not in ('rows','cases','trials')},row_keys=list(t['rows'][0]),phases=[r['phase']for r in t['rows']],first_row=t['rows'][0],groups=len(groups),first_groups=[str(p.relative_to(S))for p in groups[:3]],source_unit=subprocess.check_output(['systemctl','--user','show','timelearner-'+J,'-p','MainPID','-p','InvocationID'],text=True),capacity=Reservations.open_existing(B/'resource-reservations.sqlite3').inspect()['capacity'],data2_free_bytes=shutil.disk_usage('/mnt/disk2tb/Nmsdk-StructTrainExpData').free)))
'''
r=remote('Worker4-Ns32-archive-source-shape','4',s,timeout=45);(T/'tl-Worker4-Ns32-archive-source-shape-20261202.json').write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
