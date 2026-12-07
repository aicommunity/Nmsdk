from pathlib import Path
import os,sys,json,subprocess,hashlib,copy
base=Path('/home/user/timelearner-refactor');source=base/'source-terminal-selection-sdk-a1'
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
rootsha='3c5bfe01609a6e6bd290aa9697938e885d5904b6';name='s07-terminal-selection-sdk-elder-a1'
repo=base/'requests/terminal-selection-sdk-a1';control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderTerminalSelectionSdkA1-20261119'
previous=base/'requests/fast-n1-current-sdk-a1/Docs/StructTrain/TimeLearner/ValidationPlans/ElderFastN1CurrentSdkA1-20261116'
assert not repo.exists() and not (base/'readbacks'/name).exists() and not (base/'readbacks'/(name+'-controller')).exists()
assert source_closure(source)['root']==dict(head=rootsha,status='')
assert not any(row['state']=='held' for row in Reservations.open_existing(base/'resource-reservations.sqlite3').inspect()['leases'])
control.mkdir(parents=True)
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',PYTHONDONTWRITEBYTECODE='1')
def git(path,*args):return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(path),*args],stderr=subprocess.PIPE,env=env,timeout=150)
def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def binding(path):return dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
roles=['Rdk','Bin','Libraries/Rdk-BasicLib','Libraries/Rdk-CvBasicLib','Libraries/Rdk-HardwareLib','Libraries/Nmsdk-MotionControlLib','Libraries/Nmsdk-PulseLib']
entries={}
for role in ['root',*roles]:
    path=source if role=='root' else source/role;mapping={}
    for entry in git(path,'ls-tree','-r','-z','HEAD').split(b'\0'):
        if entry:
            header,name_raw=entry.split(b'\t',1);mode,kind,oid=header.decode().split()
            if kind=='blob':mapping[name_raw.decode()]=(mode,oid)
    entries[role]=mapping
namespace={}
for folder,dirs,files in os.walk(source):
    dirs[:]=[d for d in dirs if d!='.git']
    for filename in files:
        if filename=='.git':continue
        path=Path(folder)/filename;relative=path.relative_to(source).as_posix();assert path.is_file() and not path.is_symlink(),relative
        role=next((r for r in sorted(roles,key=len,reverse=True) if relative.startswith(r+'/')),'root')
        local=relative if role=='root' else relative[len(role)+1:];mode,oid=entries[role][local]
        raw=path.read_bytes();assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==oid,relative
        namespace[relative]=dict(git_mode=mode,git_blob=oid,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
write(control/'namespace.json',namespace)
selections=[dict(path='Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp',suites=['NativeTerminalSelection'],dialect='literal-TEST-and-attempt-invalid-budget-v1')]
ids=[]
for selection in selections:
    raw=(source/selection['path']).read_bytes();found,_=_literal_cases(raw,selection['suites'])
    ids.extend(case for case in found if case.split('/')[0] in selection['suites'])
assert len(ids)==len(set(ids))==14,(len(ids),ids)
cohort=dict(selections=selections,selected_ids=ids,
    runplan=[dict(name='measured-native-boundary-and-physical-regressions',expected_ids=ids,wall_seconds=7200)],
    partitions=[dict(name='native-readout-negative-preconditions-timing-and-physical-model',ids=ids,count=len(ids))])
write(control/'cohort.json',cohort)
job=json.loads((previous/'native-job.json').read_bytes())
job['preparation']=str(base/'readbacks'/(name+'-controller')/'inputs/preparation.json')
job['paths'].update(source=str(source),build=str(base/'build-terminal-selection-sdk-a1'),runtime=str(base/'runtime-terminal-selection-sdk-a1'),output=str(base/'readbacks'/name))
job['limits']['whole_wall_seconds']=14400
job['limits']['physical_free_floor_bytes']=256*1024**2
job['limits']['reservation_disk_bytes']=512*1024**2
for key in ('build','runtime','output'):assert not Path(job['paths'][key]).exists(),key
write(control/'native-job.json',job)
plan=dict(kind='timelearner_native_canonical_preparation',schema_version=1,workspace=str(base),
    source=dict(path=str(source),commit=rootsha,namespace=binding(control/'namespace.json')),cohort=binding(control/'cohort.json'),
    native_job=binding(control/'native-job.json'),prior_bindings=[],external_output=str(base/'readbacks'/(name+'-prepared')),
    native_tool=dict(path=str(source),commit=rootsha),require_fresh_build=True)
write(control/'canonical-plan.json',plan)
request=json.loads((previous/'canonical-request.json').read_bytes())
request.update(job_id=name+'-canonical',tool_commit=rootsha)
request['disk']=dict(minimum_free_bytes=256*1024**2,maximum_output_bytes=64*1024**2)
request['operation']['plan']=binding(control/'canonical-plan.json')
write(control/'canonical-request.json',request)
(control/'source-delivery.json').write_bytes((base/'git-transfers/terminal-selection-sdk-a1/delivery.json').read_bytes())
operator=sys.stdin.buffer.read(65537);assert 0<len(operator)<=65536;(control/'prepare-launch.py').write_bytes(operator)
(control/'PLAN.ru.md').write_text('Independent Elder fresh SDK:14 terminal selection/restore/control/C/rollback cases.512MiB declared disk reservation and256MiB free floor, admitted after removing only the verified closed obsolete build; source/runtime/primary retained. Original native30 A3:26 PASS/4 FAIL retained; empty C-state was polluted by non-const JSON lookup, corrected through value(). Explicit native terminal policy only, not enabled in cold JSON; portable export/import/replay still open. Native tests preserve actual samples/readbacks. No scientific tolerances or budgets are changed. Sources/builds/runtimes from prior attempts are retained unchanged.\n',encoding='utf-8')
(repo/'.gitattributes').write_text('* -text\n')
git(repo,'init','-q');git(repo,'config','user.name','TimeLearner Agent');git(repo,'config','user.email','timelearner@local');git(repo,'add','-f','.');git(repo,'commit','-qm','Declare fresh Linux calibration readout and retained negative preconditions')
assert source_closure(source)['root']==dict(head=rootsha,status='')
launch_env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');[launch_env.pop(key,None) for key in ('LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')]
log=base/'readbacks'/('launch-'+name+'-canonical.log')
with log.open('xb') as stream:
    child=subprocess.Popen(['/usr/bin/python3','-B','-m','Scripts.StructTrain.TimeLearner.owned_python_job','run',str(control/'canonical-request.json')],cwd=source,env=launch_env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
print(json.dumps(dict(job=name,controls=git(repo,'rev-parse','HEAD').decode().strip(),source=str(source),root=rootsha,namespace_files=len(namespace),cases=len(ids),canonical_launcher_pid=child.pid,native_build_started=False,scientific_verdict=None)))
