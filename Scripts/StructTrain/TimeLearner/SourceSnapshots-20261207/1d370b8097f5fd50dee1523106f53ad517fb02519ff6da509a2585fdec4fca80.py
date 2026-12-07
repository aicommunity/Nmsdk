from pathlib import Path
import os,sys,json,shutil,hashlib,ast,base64
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote,pack_controls
old=T/'win14-sdk-tl0d-prepare-20261130-controls';q=json.loads((old/'request.json').read_bytes())
job='win14-physical-snapshot-r6-sdk-20261202-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
source=T/'Jump12-physical-before-history-native18-20261202-r6-controls'
for name in ('root.pack','pulse.pack','root-projection.json','pulse-projection.json'):
    shutil.copyfile(source/name,D/('Pulse-projection.json'if name=='pulse-projection.json'else name))
q.update(job_id=job,source_commits={**q['source_commits'],'.':'a888128ae2a84f72b89c063202cc3ad7bf1f9744',
    'Libraries/Nmsdk-PulseLib':'aff4a110f98ed760cedb5aa772f797137981eb60'})
q['additional_cache_definitions']['NMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS']='ON'
q['scientific_models_executed']=False
worker=(old/'worker.py').read_text('utf8')
worker=worker.replace("S=B/'source-tl0d-20261130'","S=B/'source-ps-r6-20261202-r2'")
worker=worker.replace("packets=B/'downloads/git-tl0d-20261130'","packets=C")
worker=worker.replace('sdk-tl0d-build-20261130','sdk-ps-r6-build-20261202-r2')
worker=worker.replace("B/'build-tl0d-20261130'","B/'build-ps-r6-20261202-r2'")
worker=worker.replace("B/'runtime-tl0d-20261130'","B/'runtime-ps-r6-20261202-r2'")
worker=worker.replace('timeout=8000','timeout=20000')
worker=worker.replace('before=_source_snapshot(A,q[\'actor_commit\'])',"logroot=B/'jobs'/(q['job_id']+'-bootstrap');logroot.mkdir();bootstrap_log=(logroot/'bootstrap.log').open('x',encoding='utf8',buffering=1);sys.stdout=sys.stderr=bootstrap_log;before=_source_snapshot(A,q['actor_commit'])")
ast.parse(worker,feature_version=(3,10));(D/'worker.py').write_text(worker,'utf8')
q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
p=pack_controls(D,'Declare Windows14 isolated physical snapshot R6 SDK from exact source projections')
p.update(job=job,worker_sha256=q['worker_sha256'])
script='''from pathlib import Path
import ast,base64,hashlib,json,subprocess
p=PAYLOAD
B=Path('C:/Projects/TimeLearnerWorker');C=B/'controls'/p['job'];assert not C.exists()
raw=base64.b64decode(p['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==p['pack_sha256'];C.mkdir()
for args,inputbytes in [(['git','init','-q',str(C)],None),(['git','-C',str(C),'index-pack','--stdin'],raw),(['git','-C',str(C),'checkout','-qb','codex/declared-control',p['commit']],None)]:
 r=subprocess.run(args,input=inputbytes,capture_output=True,creationflags=0x08000000);assert r.returncode==0,r.stderr[-1500:]
assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==p['worker_sha256'];ast.parse((C/'worker.py').read_text('utf8'))
python=Path('C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/pythonw.exe');assert python.is_file()
ps="""[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new();$ErrorActionPreference='Stop'
$service=New-Object -ComObject Schedule.Service;$service.Connect();$folder=$service.GetFolder('\\');$name='TimeLearner-Win14-physical-snapshot-r6-20261202-r2'
$existing=$null;try{$existing=$folder.GetTask($name)}catch{};if($existing){throw 'Task already exists'}
$task=$service.NewTask(0);$task.Principal.UserId=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name;$task.Principal.LogonType=3;$task.Principal.RunLevel=1
$task.Settings.Hidden=$true;$task.Settings.ExecutionTimeLimit='PT8H';$task.Settings.MultipleInstances=2;$task.Settings.DisallowStartIfOnBatteries=$false;$task.Settings.StopIfGoingOnBatteries=$false
$action=$task.Actions.Create(0);$action.Path='PYTHON';$action.Arguments='-B -X utf8 "WORKER"';$action.WorkingDirectory='C:/Projects/TimeLearnerWorker'
$registered=$folder.RegisterTaskDefinition($name,$task,2,$task.Principal.UserId,$null,3,$null);$instance=$registered.Run($null)
@{task=$name;instance=$instance.InstanceGuid;state=$registered.State;interactive_token=$true;hidden=$task.Settings.Hidden}|ConvertTo-Json -Compress
""".replace('PYTHON',python.as_posix()).replace('WORKER',(C/'worker.py').as_posix())
command=['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',base64.b64encode(ps.encode('utf-16le')).decode()]
r=subprocess.run(command,capture_output=True,text=True,encoding='utf8',timeout=40,creationflags=0x08000000);assert r.returncode==0,r.stderr[-2000:]
print(json.dumps(dict(control_commit=p['commit'],request_sha256=hashlib.sha256((C/'request.json').read_bytes()).hexdigest(),task=json.loads(r.stdout))))
'''.replace('PAYLOAD',repr(p))
ast.parse(script)
launch=remote('Win14-physical-snapshot-r6-sdk-dispatch','14',script,py='C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8',timeout=180)
(T/'tl-Win14-physical-snapshot-r6-sdk-dispatch-20261202-r2.json').write_text(json.dumps(dict(request=q,launch=launch),indent=2)+'\n','utf8')
print(json.dumps(dict(job_id=job,launch=launch,scientific_models_executed=False)))
