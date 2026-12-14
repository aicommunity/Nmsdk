"""Stage one read-only evaluation gallery on Elder after archive verification."""
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(root))
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.dendr_case_replication import copy_exact, replicate_case
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record

assert not sys.flags.optimize
source,attempt=sys.argv[1:]
assert re.fullmatch('short20k-(cal|test)-(classic|branch)-(f|f1|f5)-20261212-a1',source)
assert re.fullmatch('a[1-9][0-9]?',attempt)
job=source.replace('short20k-','short20k-gallery-').removesuffix('-a1')+'-'+attempt
work=root.parent/'management/short20k-20261212-a1'
ctx=contexts(json.loads((work.parent/'matrix-manager-20261211-a11/storage.json').read_bytes()))
primary=ctx['primary'].checked()
proof=primary/'runs/short20k-evaluation-archive-bridge-20261212-a2'/(source+'.json')
witness=proof.read_bytes()
a=json.loads(witness)
assert a['request_id']==source and a['source_jobs']==[source] and a['replica_verified']
assert a['resource_closure_verified'] and a['source_namespace_unchanged']
data=Path(__file__).with_name('evaluation_gallery.py').read_bytes()
ast.parse(data)
controls=work/job
controls.mkdir()
(controls/'worker.py').write_bytes(data)
request=dict(job_id=job,source_job=source,attempt=attempt,kind='dendr_timelearner2_closed_evaluation_gallery',
             schema_version=1,worker_sha256=hashlib.sha256(data).hexdigest(),
             source_proof_sha256=hashlib.sha256(witness).hexdigest(),Native_calls=0,new_scientific_windows=0)
write_json_record(controls/'request.json',request,output_root=controls)
pub=primary/'runs'/(job+'-declaration')
pub.mkdir()
for path in list(controls.iterdir())+[Path(__file__)]:
    if path.parent==controls:
        for context in ctx.values():
            copy_exact(path,context.checked()/'incoming'/job/path.name)
    write_json_record(pub/(path.name+'.archive.json'),store(path,ctx['primary']),output_root=pub)
assert replicate_case(ctx,pub.name)['all_destinations_verified']
code="""import json,shutil,subprocess,hashlib
from pathlib import Path
base=Path('/home/user/dendr-timelearner2')
primary=Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
job=JOB
control=base/'controls'/job
assert not control.exists() and not (base/'readbacks'/job).exists()
shutil.copytree(primary/'incoming'/job,control)
request=json.loads((control/'request.json').read_bytes())
assert request==REQUEST
source=request['source_job']
proof=primary/'runs/short20k-evaluation-archive-bridge-20261212-a2'/(source+'.json')
assert hashlib.sha256(proof.read_bytes()).hexdigest()==request['source_proof_sha256']
assert hashlib.sha256((control/'worker.py').read_bytes()).hexdigest()==request['worker_sha256']
unit='dendr-timelearner2-'+job+'.service'
subprocess.run(['systemd-run','--user','--unit='+unit,'--property=MemoryMax=4294967296',
                '--property=MemorySwapMax=0','--property=RuntimeMaxSec=3900',
                '/usr/bin/python3','-B',str(control/'worker.py'),source,request['attempt']],check=True)
handle=subprocess.check_output(['systemctl','--user','show',unit,'-p','MainPID','-p','ActiveState','-p','InvocationID'],text=True)
print(json.dumps(dict(job=job,handle=handle,Native_calls=0)))
""".replace('JOB',repr(job)).replace('REQUEST',repr(request))
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],
                 input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000)
assert r.returncode==0,r.stderr
launch=json.loads(r.stdout)
write_json_record(work/(job+'-launch.json'),launch,output_root=work)
print(launch)
