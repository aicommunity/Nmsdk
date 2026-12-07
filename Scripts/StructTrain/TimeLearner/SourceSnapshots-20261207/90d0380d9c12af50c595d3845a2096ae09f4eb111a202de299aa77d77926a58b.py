from pathlib import Path
import hashlib,json,os,socket,subprocess,sys,unittest
b=Path('/home/user/timelearner-refactor');s=b/'source-python-output-monitor-a1';payload=json.loads(sys.stdin.buffer.read());sha=payload['source_root'];assert len(sha)==40
sys.dont_write_bytecode=True;env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
env.pop('GIT_NO_LAZY_FETCH',None)
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-c','submodule.recurse=false','-C',str(s),*args],env=env,stderr=subprocess.PIPE,timeout=120).decode().strip()
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
try:
 assert s.is_dir()
 if (s/'.git/index.lock').exists():
  print(json.dumps(dict(prepared=False,reason='source_materialization_still_locked',scientific_verdict=None)));raise SystemExit(0)
 assert git('rev-parse','HEAD')==sha and not git('status','--porcelain','--ignore-submodules=all')
 for row in git('ls-tree','-r','HEAD').splitlines():
  meta,path=row.split('\t',1);mode,kind,oid=meta.split()
  if kind=='blob' and Path(path).name in ('.gitignore','.gitattributes','.gitmodules'):git('cat-file','blob',oid)
 sys.path.insert(0,str(s))
 from Scripts.StructTrain.TimeLearner import validation
 from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,_source_snapshot
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
 old=b/'readbacks/s05-terminal-export-console16-elder-a1';closed=inspect(old/'process/contained');process=json.loads((old/'controller-result.json').read_bytes())
 assert closed['all_processes_closed'] and process['execution']=='process_error' and 'timelearner-cli-interface-' in process['reason']
 assert len(list((old/'worker/tmp/console-native').glob('*/result.json')))==8
 assert Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
 name='s10-output-monitor-unit-elder-a2';repo=b/'requests/output-monitor-unit-a2';control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderOutputMonitorUnitA2-20261120';assert not repo.exists();control.mkdir(parents=True)
 module='Scripts.StructTrain.TimeLearner.tests.test_owned_python_job';ids=[x.id() for x in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==19 and not any('_FailedTest' in x for x in ids)
 suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures={});validation.preflight(suite,{});write(control/'suite.json',suite)
 request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=sha,limits=dict(memory_bytes=1024**3,tasks=64,maximum_wall_seconds=1200),disk=dict(minimum_free_bytes=2*1024**3,maximum_output_bytes=256*1024**2),operation=dict(kind='python-controller-validation',source=dict(path=str(s),commit=sha),suite=dict(path=str(control/'suite.json'),sha256=hashlib.sha256((control/'suite.json').read_bytes()).hexdigest()),fixtures={}))
 validate_request(request);snapshot=_source_snapshot(s,sha);write(control/'request.json',request);write(control/'source.json',snapshot);write(control/'prior-Console16-failure.json',dict(process=process,closure=closed,completed_cases=8,full_suite_pass=False,primary_retained=True,scientific_verdict=None));(control/'producer.py').write_text(payload['producer_source'],encoding='utf-8');(repo/'.gitattributes').write_text('* -text\n')
 def controls_git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=120).decode().strip()
 controls_git('init','-q');controls_git('config','user.name','TimeLearner Agent');controls_git('config','user.email','timelearner@local');controls_git('add','-f','.');controls_git('commit','-qm','Pin production output traversal regressions after actual Console monitor failure')
 print(json.dumps(dict(prepared=True,started=False,source=str(s),source_root=sha,request=str(control/'request.json'),controls=controls_git('rev-parse','HEAD'),expected_methods=len(ids),CXX_source_runtime_changed=False,scientific_verdict=None)))
except Exception as error:
 print(json.dumps(dict(prepared=False,error_type=type(error).__name__,reason=str(error),traceback=__import__('traceback').format_exc(),scientific_verdict=None)));raise SystemExit(1)
