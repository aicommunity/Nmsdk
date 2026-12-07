from pathlib import Path
import sys,json,base64,hashlib,subprocess,os,socket,unittest
b=Path('/home/user/timelearner-refactor');source=b/'source-retained-stopped-export-audit-a1';repo=b/'requests/retained-stopped-export-audit-a2';payload=json.load(sys.stdin);sha='926dc94f4154be30546181ed55ede16f40349103'
assert payload['kind']=='timelearner_exact_git_python_projection' and payload['commit']==sha and not repo.exists()
env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1');os.environ.update(env);sys.dont_write_bytecode=True
def git(path,*args,data=None):return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(path),*args],input=data,stderr=subprocess.PIPE,env=env,timeout=180)
if not source.exists():
 source.mkdir()
 git(source,'init','-q');pack=base64.b64decode(payload['git_pack_base64'],validate=True);assert len(pack)==payload['pack_bytes'] and hashlib.sha256(pack).hexdigest()==payload['pack_sha256'];git(source,'index-pack','--stdin','--promisor',data=pack);del pack
 for k,v in [('core.autocrlf','false'),('core.eol','lf'),('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true'),('gc.auto','0')]:git(source,'config',k,v)
 (source/'.git/shallow').write_text(sha+'\n');git(source,'sparse-checkout','init','--no-cone');git(source,'sparse-checkout','set','--no-cone','/Scripts/','/.gitattributes','/.gitmodules');git(source,'checkout','--detach',sha)
else:
 assert git(source,'rev-parse','HEAD').decode().strip()==sha
for name,record in payload['namespace'].items():
 f=source/name;assert f.is_file() and not f.is_symlink();raw=f.read_bytes();assert len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256'],name
assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner import validation
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,_fixture_snapshot
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.contained_process import inspect
original=b/'readbacks/s10-single-complete-sweep-branch-elder-a3';controller=original.with_name(original.name+'-controller');failure=json.loads((controller/'supervisor-result.json').read_bytes());assert failure['reason']['reason']=='owned_native_disk_budget' and failure['outer_closed'];assert inspect(original/'branch/process/contained')['all_processes_closed']
assert Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
collector=b/'readbacks/s11-single-sweep-interrupted-primary-elder-a2/worker';assert json.loads((collector/'terminal.json').read_bytes())['operation_passed']
manifest=json.loads((collector/'primary-bundle-manifest.json').read_bytes());root=next(r for r in manifest['roots'] if r['directory']==str(original));record=root['files']['branch/native/train_stopped_state.json'];assert record['bytes']==958170225
repo.mkdir(parents=True);d=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderRetainedStoppedExportAuditA2-20261118';d.mkdir(parents=True);expected=repo/'fixtures/expectations';expected.mkdir(parents=True)
(expected/'expected.json').write_text(json.dumps(dict(kind='timelearner_retained_stopped_export_expectations',schema_version=1,state_file='train_stopped_state.json',bytes=record['bytes'],sha256=record['sha256'],original_job=original.name,original_failure=failure['reason']['reason']),indent=2)+'\n')
bindings=dict(TIMELEARNER_RETAINED_STOPPED_EXPORT=str(original/'branch/native'),TIMELEARNER_RETAINED_STOPPED_EXPECTATIONS=str(expected));fixtures={}
for name,path in bindings.items():
 count,fp=validation.fixture_fingerprint(Path(path),'**/*.json');fixtures[name]=dict(pattern='**/*.json',files=count,fingerprint=fp)
module='Scripts.StructTrain.TimeLearner.tests.test_retained_stopped_export';ids=[t.id() for t in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==1 and '_FailedTest' not in ids[0]
name='s05-retained-stopped-export-audit-elder-a2';suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures=fixtures);validation.preflight(suite,bindings);(d/'suite.json').write_text(json.dumps(suite,indent=2)+'\n')
request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=sha,limits=dict(memory_bytes=24*1024**3,tasks=32,maximum_wall_seconds=7200),disk=dict(minimum_free_bytes=512*1024**2,maximum_output_bytes=64*1024**2),operation=dict(kind='python-validation',source=dict(path=str(source),commit=sha),suite=dict(path=str(d/'suite.json'),sha256=hashlib.sha256((d/'suite.json').read_bytes()).hexdigest()),fixtures=bindings,fixture_byte_limits=dict(maximum_file_bytes=1024**3,maximum_total_bytes=4*1024**3)))
_fixture_snapshot(suite,bindings,**request['operation']['fixture_byte_limits']);validate_request(request);(d/'request.json').write_text(json.dumps(request,indent=2)+'\n');(d/'source-namespace.json').write_text(json.dumps(payload['namespace'],indent=2)+'\n');(d/'source-git-pack.json').write_text(json.dumps(dict(commit=sha,pack_bytes=payload['pack_bytes'],pack_sha256=payload['pack_sha256'],projection='All Scripts and root Git metadata only; SDK gitlinks not materialized'))+'\n')
(d/'prepare.py').write_text(payload['operator_source']);(d/'.gitattributes').write_text('* -text\n');(d/'PLAN.ru.md').write_text('Separate production DATA audit of archived original958170225-byte stopped model after original output-budget interruption. Full source bytes/digest/measurement archive replay and actual model parameters, optional missing summary not fabricated. Original failure, missing native execution manifest and no successful Train claim retained. Existing authoritative CAS primary already published. No native Calculate, import or Test in this audit; no new Train.24GiB contained memory,7200s,64MiB output ceiling,512MiB free floor. Exact Git Scripts projection, source/fixtures checked before/after;1 real-source case, full raw files remain immutable.\n')
git(repo,'init','-q');git(repo,'config','user.name','TimeLearner Agent');git(repo,'config','user.email','timelearner@local');git(repo,'config','core.autocrlf','false');git(repo,'add','-f','.');git(repo,'commit','-qm','Declare independent replay of original interrupted Elder stopped export DATA')
print(json.dumps(dict(prepared=True,started=False,job=name,source=str(source),root=sha,source_files=len(payload['namespace']),controls=git(repo,'rev-parse','HEAD').decode().strip(),request=str(d/'request.json'),raw_state=record,tests=1,fixtures=fixtures)))
