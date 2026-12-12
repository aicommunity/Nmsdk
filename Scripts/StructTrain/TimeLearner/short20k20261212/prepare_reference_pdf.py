"""Finite24-case retained-data analysis, gated by closed E/Data4 publication."""
import sys,json,hashlib,ast,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
W=Path(__file__).parent;R=W.parent.parent/'nmsdk';sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact,replicate_case
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
job='short20k-reference-pdf-20261212-a1'
C=W/job
src=R/'Scripts/StructTrain/TimeLearner/short20k20261212/reference_pdf.py'
data=src.read_bytes()
ast.parse(data)
source='short20k-all-reference-analysis-20261212-a2'
control=json.loads((W/source/'request.json').read_bytes())
cases=json.loads((R/'Docs/StructTrain/DendrTimeLearner2/ShortReferenceReceipts-20261212-a1.json').read_bytes())['cases']
ids=[r['case_id'] for r in cases]
assert len(ids)==24 and set(ids)==set(control['locations'])
C.mkdir()
(C/'worker.py').write_bytes(data)
q=dict(job_id=job,kind='dendr_timelearner2_closed_reference_pdf',schema_version=1,
       worker_sha256=hashlib.sha256(data).hexdigest(),source_job=source,source_sha256=control['worker_sha256'],
       case_ids=ids,maximum_conditions=24,Native_calls=0,new_scientific_windows=0)
write_json_record(C/'request.json',q,output_root=C)
ctx=contexts(json.loads((W.parent/'matrix-manager-20261211-a11/storage.json').read_bytes()));P=ctx['primary'].checked();pub=P/'runs'/(job+'-declaration');pub.mkdir()
for path in list(C.iterdir())+[Path(__file__)]:
 if path.parent==C:
  for context in ctx.values():copy_exact(path,context.checked()/'incoming'/job/path.name)
 write_json_record(pub/(path.name+'.archive.json'),store(path,ctx['primary']),output_root=pub)
assert replicate_case(ctx,pub.name)['all_destinations_verified']
code='''import json,shutil,subprocess,hashlib
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');J='short20k-reference-pdf-20261212-a1';C=B/'controls'/J;assert not C.exists();shutil.copytree(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data/incoming')/J,C);q=json.loads((C/'request.json').read_bytes());assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==q['worker_sha256']
subprocess.run(['systemd-run','--user','--unit=dendr-timelearner2-'+J+'.service','--property=MemoryMax=4294967296','--property=MemorySwapMax=0','--property=RuntimeMaxSec=1800','/usr/bin/python3','-B',str(C/'worker.py')],capture_output=True,check=True)
r=subprocess.run(['systemctl','--user','show','dendr-timelearner2-'+J+'.service','-p','MainPID','-p','ActiveState','-p','InvocationID'],capture_output=True,text=True,check=True);print(json.dumps(dict(job=J,handle=r.stdout,Native_calls=0)))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;v=json.loads(r.stdout);write_json_record(W/(job+'-launch.json'),v,output_root=W);print(json.dumps(v))
