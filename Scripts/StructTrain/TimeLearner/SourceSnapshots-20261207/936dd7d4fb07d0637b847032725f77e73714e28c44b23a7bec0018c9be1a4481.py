from pathlib import Path, PurePosixPath
import hashlib, json, os, socket, subprocess, sys, tarfile, unittest

b=Path('/home/user/timelearner-refactor');s=b/'source-recorded-terminal-source-a1';root='1cac1b0e04dc0a7ce009813b9814c340ade1edd4'
sys.path.insert(0,str(s));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.external_archive import resolve
from Scripts.StructTrain.TimeLearner.owned_native_job import status
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request,_fixture_snapshot
from Scripts.StructTrain.TimeLearner import validation
from Scripts.StructTrain.TimeLearner.runtime import snapshot,applied_loader_environment
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations

closed=status(b/'readbacks/s07-terminal-recognition-sdk-elder-a1-controller')
assert not closed['supervisor_live'] and closed['result']['outer_closed'] and all(x['closure']['all_processes_closed'] for x in closed['result']['children_closed'])
native=b/'readbacks/s07-terminal-recognition-sdk-elder-a1';terminal=json.loads((native/'terminal.json').read_bytes())
assert terminal['built'] and terminal['actual_audited_assertion_passed_cpp_cases']==7 and not terminal['actual_audited_failed_cpp_ids']
assert Reservations.open_existing(b/'resource-reservations.sqlite3').inspect()['reserved']['slots']==0

name='s07-terminal-console-remaining12-elder-a1';repo=b/'requests/terminal-console-remaining12-a1'
control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderTerminalConsoleRemaining12A1-20261119'
controls=control/'console';controls.mkdir(parents=True,exist_ok=True)
assert not (control/'request.json').exists() and not (b/'readbacks'/name).exists()
fixture=b/'publications/terminal-console-remaining12-fixture-a1';fixture.mkdir(parents=True,exist_ok=True)
all_cases={f'configured9-{t}-terminal-{m}-{n}-completed' for t in ('classic','branch') for m in ('fixed4','window5') for n in ('N0','N1')}
all_cases|={f'{t}-terminal-actual-{m}-{n}' for t in ('classic','branch') for m in ('fixed4','window5') for n in ('N0','N1')}
previous={f'configured9-{t}-terminal-window5-N1-completed' for t in ('classic','branch')}|{f'{t}-terminal-actual-window5-N1' for t in ('classic','branch')}
selected=sorted(all_cases-previous);assert len(selected)==12
ar=Path('/mnt/nmsdk-structtrain-archive');parent=json.loads((ar/'experiments/2026-11-19/native-terminal-portable/m40-a8-accepted.json').read_bytes())
assert parent['passed_cases']==78 and parent['primary']['sha256']=='d985e6e5ba094fb315385e00334335818100908461bdacf0183e52c53643d6cc'
files={}
with tarfile.open(resolve(parent['primary'],ar),'r:gz') as tar:
    manifest=json.load(tar.extractfile('manifest.json'))
    for case in selected:
        relative=case+'/cold9-job.json';member='native/terminal-portable-and-configured-native78/native-composite/'+relative
        raw=tar.extractfile(member).read();expected=manifest['files'][member]
        assert 0<len(raw)<4*1024**2 and len(raw)==expected['bytes'] and hashlib.sha256(raw).hexdigest()==expected['sha256']
        target=fixture/relative;target.parent.mkdir(exist_ok=True)
        if target.exists():assert target.read_bytes()==raw
        else:target.write_bytes(raw)
        files[relative]=dict(member=member,bytes=len(raw),sha256=expected['sha256'])

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
rt=b/'runtime-terminal-recognition-sdk-a1';existing=json.loads((native/'measured-native-boundary-and-physical-regressions-runtime.json').read_bytes())
with applied_loader_environment(existing):
    runtime=snapshot(b/'source-terminal-recognition-sdk-a1',rt/'NeuroModelerConsole',rt/'NeuroModelerConsole.ini',b/'build-terminal-recognition-sdk-a1/CMakeCache.txt')
verify_runtime(runtime);assert runtime['source_closure']['root']['head']=='893b7344eb8794e5ef981eb133e669b6060e5aa3'
write(controls/'runtime.json',runtime)
job=b/'readbacks'/name
write(controls/'declaration.json',dict(runtime=str(controls/'runtime.json'),corpus=str(fixture),controller=str(job/'process/contained'),output=str(job/'worker/tmp/console-native'),selected_cases=selected))
write(controls/'fixture-origin.json',dict(parent_primary=parent['primary'],files=files,selected_cases=selected,previously_passed_cases=sorted(previous),
    native_root='893b7344eb8794e5ef981eb133e669b6060e5aa3',native_pulse='c508392a8c963ceb639050d737717bff0d853b3a',Python_root=root,
    scope='Remaining twelve declared N2 real Console cold9 preflight/Train/transfer cases. New Train operations use original profile images, never the original learned states as seeds. Native78 primary supplies only immutable signed cold-job declarations. No N4 scientific convergence claim.',scientific_verdict=None))
module='Scripts.StructTrain.TimeLearner.tests.test_terminal_console_pipeline'
ids=[test.id() for test in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))];assert len(ids)==2 and not any('_FailedTest' in test for test in ids)
bindings={'TIMELEARNER_TERMINAL_CONSOLE':str(controls),'TIMELEARNER_NATIVE_TERMINAL_CONFIGURATION9':str(fixture),'TIMELEARNER_CONSOLE_RUNTIME_FILES':str(rt)}
patterns={'TIMELEARNER_TERMINAL_CONSOLE':'*.json','TIMELEARNER_NATIVE_TERMINAL_CONFIGURATION9':'**/*.json','TIMELEARNER_CONSOLE_RUNTIME_FILES':'NeuroModelerConsole'}
declarations={}
for key,folder in bindings.items():
    count,fingerprint=validation.fixture_fingerprint(Path(folder),patterns[key]);declarations[key]=dict(pattern=patterns[key],files=count,fingerprint=fingerprint)
suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures=declarations)
validation.preflight(suite,bindings);write(control/'suite.json',suite)
operation=dict(kind='python-controller-validation',source=dict(path=str(s),commit=root),suite=dict(path=str(control/'suite.json'),sha256=hashlib.sha256((control/'suite.json').read_bytes()).hexdigest()),fixtures=bindings,fixture_byte_limits=dict(maximum_file_bytes=256*1024**2,maximum_total_bytes=512*1024**2))
request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=root,
    limits=dict(memory_bytes=8*1024**3,tasks=128,maximum_wall_seconds=14400),disk=dict(minimum_free_bytes=1024**3,maximum_output_bytes=1024**3),operation=operation)
validate_request(request);_fixture_snapshot(suite,bindings,**operation['fixture_byte_limits']);write(control/'request.json',request)
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
def git(*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(repo),*args],env=env,stderr=subprocess.PIPE,timeout=120)
git('init','-q');git('config','user.name','TimeLearner Agent');git('config','user.email','timelearner@local');git('add','-f','.');git('commit','-qm','Declare remaining twelve real Console terminal transfer cases on Elder')
print(json.dumps(dict(prepared=True,started=False,job=name,request=str(control/'request.json'),actor_root=root,source=str(s),controls=git('rev-parse','HEAD').decode().strip(),runtime_fingerprint=runtime['runtime_fingerprint'],selected_cases=selected,scientific_verdict=None)))
