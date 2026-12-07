from pathlib import Path
import hashlib, json, os, shutil, socket, subprocess, sys, tarfile

b=Path('/home/user/timelearner-refactor');s=b/'source-terminal-production-actor-a3';root='e93edd316443ac8ff92de72e12b972ed63724aa8'
seed=b/'source-recorded-terminal-source-a1';env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
def git(path,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(path),*args],env=env,stderr=subprocess.PIPE,timeout=120)
assert not s.exists();git(seed,'cat-file','-e',root+'^{commit}')
subprocess.run(['git','clone','--shared','--no-checkout',str(seed),str(s)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,env=env,timeout=120)
git(s,'sparse-checkout','init','--cone');git(s,'sparse-checkout','set','Scripts');git(s,'checkout','--detach',root)
assert not git(s,'status','--porcelain','--ignore-submodules=all').strip();sys.path.insert(0,str(s))
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.native_data_checks import validate_request,_bound_runtime,resources
from Scripts.StructTrain.TimeLearner.finite_train import preflight_jobs

name='s11-terminal-n4-classic-on-elder-a1';repo=b/'requests/terminal-science-classic-on-a1'
control=repo/'Docs/StructTrain/TimeLearner/Experiments/TerminalScienceABN4Elder-20261119';control.mkdir(parents=True,exist_ok=False)
ar=Path('/mnt/nmsdk-structtrain-archive');parent=json.loads((ar/'experiments/2026-11-19/native-terminal-portable/production13-console4-a3.json').read_bytes())
assert parent['production_passed'] and parent['primary']['sha256']=='2a5992a0559d45298c10ced24da130303d3edd860568a4cc50ebe2a6ef312b1b'
prefix='science-declaration/controls/'
original_repo=Path('/media/user/Data/TimeLearnerRefactor/requests/terminal-science-ab-n4-production-a1')
request_member=prefix+'Docs/StructTrain/TimeLearner/Experiments/TerminalScienceABN4Production-20261119/classic-on-request.json'
files={}
with tarfile.open(resolve(parent['primary'],ar),'r:gz') as tar:
    manifest=json.load(tar.extractfile('manifest.json'))
    raw=tar.extractfile(request_member).read();expected=manifest['files'][request_member]
    assert len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256']
    original=json.loads(raw);assert original['job_id']=='s11-terminal-n4-classic-on-m40-a1'
    assert hashlib.sha256(raw).hexdigest()=='ad16d51828bc5569f091fcde9c343aaf1c2a1af2310147a99f617ffb5a916e22'
    (control/'original-m40-request.json').write_bytes(raw)
    for row in original['inputs']:
        member=prefix+Path(row['path']).relative_to(original_repo).as_posix()
        raw=tar.extractfile(member).read();expected=manifest['files'][member]
        assert 0<len(raw)<=64*1024**2 and len(raw)==row['bytes']==expected['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']==expected['sha256']
        target=control/row['name'];assert target.parent==control;target.write_bytes(raw)
        files[row['name']]=dict(member=member,bytes=len(raw),sha256=row['sha256'])

def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')
runtime_source=b/'requests/terminal-console-remaining12-a1/Docs/StructTrain/TimeLearner/ValidationPlans/ElderTerminalConsoleRemaining12A1-20261119/console/runtime.json'
runtime_raw=runtime_source.read_bytes();(control/'runtime.json').write_bytes(runtime_raw)
request=json.loads(json.dumps(original));request.update(job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=root,
    source=dict(path=str(b/'source-terminal-recognition-sdk-a1'),commit='893b7344eb8794e5ef981eb133e669b6060e5aa3'),
    runtime_manifest=dict(path=str(control/'runtime.json'),sha256=hashlib.sha256(runtime_raw).hexdigest()),disk=dict(minimum_free_bytes=2*1024**3,maximum_output_bytes=12*1024**3))
for row in request['inputs']:row['path']=str(control/row['name'])
assert request['cases']==original['cases'] and request['limits']==original['limits']
validate_request(request);preflight_jobs(request);runtime=_bound_runtime(request)
write(control/'request.json',request);resources(request,runtime,control/'request.json')
write(control/'declaration.json',dict(kind='timelearner_N4_science_worker_assignment',schema_version=1,
    parent_primary=parent['primary'],original_request_sha256=hashlib.sha256((control/'original-m40-request.json').read_bytes()).hexdigest(),
    original_m40_job_not_started=True,job=name,files=files,all_native_job_and_initial_bytes_unchanged=True,
    search_budgets_and_tolerances_unchanged=True,worker_host=socket.gethostname(),Python_root=root,native_root=request['source']['commit'],
    native_pulse='c508392a8c963ceb639050d737717bff0d853b3a',runtime_fingerprint=runtime['runtime_fingerprint'],
    disk_policy=request['disk'],disk_capacity_required_before_launch=sum(request['disk'].values()),
    separate_build_requires_explicit_runtime_identity=True,engineering_Console_remaining12_not_yet_accepted=True,started=False,scientific_verdict=None))
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n')
git(repo,'init','-q');git(repo,'config','user.name','TimeLearner Agent');git(repo,'config','user.email','timelearner@local');git(repo,'add','-f','.');git(repo,'commit','-qm','Assign unchanged N4 Classic On science inputs to matching Elder native SDK')
print(json.dumps(dict(prepared=True,started=False,job=name,request=str(control/'request.json'),actor_root=root,source=str(s),controls=git(repo,'rev-parse','HEAD').decode().strip(),native_root=request['source']['commit'],runtime_fingerprint=runtime['runtime_fingerprint'],unchanged_case=original['cases'][0],disk_free=shutil.disk_usage(b).free,required_free=sum(request['disk'].values()),scientific_verdict=None)))
