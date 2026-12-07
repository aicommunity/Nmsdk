from pathlib import Path
import hashlib,json,os,socket,subprocess,sys,unittest
b=Path('/home/user/timelearner-refactor');s=b/'source-terminal-export-linux-a1';root='bd9ea23aedd3520c2695fc6cb1d083921053f888';sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.owned_native_job import status
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,_fixture_snapshot
from Scripts.StructTrain.TimeLearner import validation
from Scripts.StructTrain.TimeLearner.runtime import snapshot,applied_loader_environment,source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
parent='s05-terminal-export-linux-elder-a1';closed=status(b/'readbacks'/(parent+'-controller'))
if closed['supervisor_live'] or not (closed['outer'] or {}).get('all_processes_closed'):
 print(json.dumps(dict(prepared=False,reason='same_native108_job_still_running',scientific_verdict=None)));raise SystemExit(0)
assert closed['result']['outer_closed'] and all(x['closure']['all_processes_closed'] for x in closed['result']['children_closed'])
native=b/'readbacks'/parent;terminal=json.loads((native/'terminal.json').read_bytes())
assert terminal['built'] and terminal['actual_audited_assertion_passed_cpp_cases']==108 and not terminal['actual_audited_failed_cpp_ids']
assert source_closure(s)['root']==dict(head=root,status='') and Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0
name='s05-terminal-export-console16-elder-a1';repo=b/'requests/terminal-export-console16-a1';control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderTerminalExportConsole16A1-20261120';controls=control/'console'
fixture=b/'publications/terminal-export-console16-fixture-a1';job=b/'readbacks'/name;assert not repo.exists() and not fixture.exists() and not job.exists()
controls.mkdir(parents=True);fixture.mkdir(parents=True)
selected=sorted({f'configured9-{t}-terminal-{m}-{n}-completed' for t in ('classic','branch') for m in ('fixed4','window5') for n in ('N0','N1')}|{f'{t}-terminal-actual-{m}-{n}' for t in ('classic','branch') for m in ('fixed4','window5') for n in ('N0','N1')});assert len(selected)==16
leaf=native/'terminal-export-recovery-native108';origin=leaf/'native-composite';files={}
for case in selected:
 src=origin/case/'cold9-job.json';raw=src.read_bytes();assert 0<len(raw)<4*1024**2
 target=fixture/case/'cold9-job.json';target.parent.mkdir();target.write_bytes(raw);files[case+'/cold9-job.json']=dict(source=str(src),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
rt=b/'runtime-terminal-export-linux-a1';existing=json.loads((native/'terminal-export-recovery-native108-runtime.json').read_bytes())
with applied_loader_environment(existing):runtime=snapshot(s,rt/'NeuroModelerConsole',rt/'NeuroModelerConsole.ini',b/'build-terminal-export-linux-a1/CMakeCache.txt')
verify_runtime(runtime);assert runtime['source_closure']['root']['head']==root and runtime['source_closure']['Libraries/Nmsdk-PulseLib']['head']=='1c8d0112061cb9025ef9205b0d8d735d62fcbe39'
write(controls/'runtime.json',runtime);write(controls/'declaration.json',dict(runtime=str(controls/'runtime.json'),corpus=str(fixture),controller=str(job/'process/contained'),output=str(job/'worker/tmp/console-native'),selected_cases=selected))
write(controls/'fixture-origin.json',dict(native_job=parent,source_root=root,source_pulse='1c8d0112061cb9025ef9205b0d8d735d62fcbe39',all_native108_passed=True,all_native_groups_closed=True,files=files,selected_cases=selected,scope='All16 original N2 Classic/Branch, fixed/window,N0/N1, completed and changed-graph stopped Console cold9 preflight/Train/transfer. Original profiles only, no learned state as seed. Exercises actual changed Console model sink/staged writer and final audited marker. Does not assert N4 convergence/selectivity or substitute for scientific experiments.',scientific_verdict=None))
module='Scripts.StructTrain.TimeLearner.tests.test_terminal_console_pipeline';ids=[test.id() for test in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==2 and not any('_FailedTest' in test for test in ids)
bindings={'TIMELEARNER_TERMINAL_CONSOLE':str(controls),'TIMELEARNER_NATIVE_TERMINAL_CONFIGURATION9':str(fixture),'TIMELEARNER_CONSOLE_RUNTIME_FILES':str(rt)};patterns={'TIMELEARNER_TERMINAL_CONSOLE':'*.json','TIMELEARNER_NATIVE_TERMINAL_CONFIGURATION9':'**/*.json','TIMELEARNER_CONSOLE_RUNTIME_FILES':'NeuroModelerConsole'}
declarations={}
for key,folder in bindings.items():
 count,fingerprint=validation.fixture_fingerprint(Path(folder),patterns[key]);declarations[key]=dict(pattern=patterns[key],files=count,fingerprint=fingerprint)
suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures=declarations);validation.preflight(suite,bindings);write(control/'suite.json',suite)
operation=dict(kind='python-controller-validation',source=dict(path=str(s),commit=root),suite=dict(path=str(control/'suite.json'),sha256=hashlib.sha256((control/'suite.json').read_bytes()).hexdigest()),fixtures=bindings,fixture_byte_limits=dict(maximum_file_bytes=256*1024**2,maximum_total_bytes=512*1024**2))
request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=root,limits=dict(memory_bytes=8*1024**3,tasks=128,maximum_wall_seconds=14400),disk=dict(minimum_free_bytes=2*1024**3,maximum_output_bytes=1024**3),operation=operation)
validate_request(request);_fixture_snapshot(suite,bindings,**operation['fixture_byte_limits']);write(control/'request.json',request)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=120)
git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('add','-f','.');git('commit','-qm','Pin full16 actual cold Console Train and transfer cases after native108 closure')
print(json.dumps(dict(prepared=True,started=False,job=name,request=str(control/'request.json'),source=str(s),source_root=root,controls=git('rev-parse','HEAD').decode().strip(),selected_cases=selected,runtime_fingerprint=runtime['runtime_fingerprint'],scientific_verdict=None)))
