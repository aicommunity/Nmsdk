from pathlib import Path
import os,sys,json,subprocess,hashlib,copy
sys.dont_write_bytecode=True
base=Path('/home/user/timelearner-refactor');source=base/'source-terminal-export-linux-a1'
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
rootsha='bd9ea23aedd3520c2695fc6cb1d083921053f888';name='s05-terminal-export-linux-elder-a1'
repo=base/'requests/terminal-export-linux-a1';control=repo/'Docs/StructTrain/TimeLearner/ValidationPlans/ElderTerminalExportLinuxA1-20261120'
previous=base/'requests/terminal-recognition-sdk-a1/Docs/StructTrain/TimeLearner/ValidationPlans/ElderTerminalRecognitionSdkA1-20261119'
assert not repo.exists() and not (base/'readbacks'/name).exists() and not (base/'readbacks'/(name+'-controller')).exists()
assert source_closure(source)['root']==dict(head=rootsha,status='')
reservation_state=Reservations.open_existing(base/'resource-reservations.sqlite3').inspect()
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
selections=[dict(path='Tests/Integration/Libraries/Test_PulseLib_BoundedTraining.cpp',suites=['BoundedTrainingMeasuredBoundary','BoundedTrainingN1TimingNeighbourhood','BoundedTrainingBudgetBoundary'],dialect='literal-TEST-and-attempt-invalid-budget-v1'),dict(path='Tests/Integration/Libraries/Test_PulseLib_PhysicalModelData.cpp',suites=['NativePhysicalModelData'],dialect='literal-TEST-and-attempt-invalid-budget-v1'),dict(path='Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp',suites=['NativeMeasuredBoundary','NativeTerminalSelection','NativeTerminalPlainPackage','NativeJointCapacitance','NativePostTuneBoundaryGuards'],dialect='literal-TEST-and-attempt-invalid-budget-v1')]
selections.append(dict(path='Tests/Integration/Libraries/Test_PulseLib_CompositeTraining.cpp',suites=['NativeTerminalCompositePackage','NativeActualCompositeTerminalRestore','NativeTerminalConfiguration','NativeTerminalConfiguredEntry','NativeTerminalRecoveryExport','NativeRecoveryPackage7'],dialect='literal-TEST-and-attempt-invalid-budget-v1'))
selections.insert(0,dict(path='Tests/Integration/Libraries/Test_PulseLib_ClassImages.cpp',suites=['RdkIntegralXml','RdkXmlStorage'],dialect='literal-TEST-and-attempt-invalid-budget-v1'))
ids=[]
for selection in selections:
    raw=(source/selection['path']).read_bytes();found,_=_literal_cases(raw,selection['suites'])
    ids.extend(case for case in found if case.split('/')[0] in selection['suites'])
assert len(ids)==len(set(ids))==108,(len(ids),ids)
assert sum(x.startswith('NativeTerminalConfiguration/') for x in ids)==2
assert sum(x.startswith('NativeTerminalConfiguredEntry/') for x in ids)==8
cohort=dict(selections=selections,selected_ids=ids,runplan=[dict(name='terminal-export-recovery-native108',expected_ids=ids,wall_seconds=10800)],partitions=[dict(name='terminal-export-recovery108',ids=ids,count=108)])
write(control/'cohort.json',cohort)
job=json.loads((previous/'native-job.json').read_bytes())
job['preparation']=str(base/'readbacks'/(name+'-controller')/'inputs/preparation.json')
job['paths'].update(source=str(source),build=str(base/'build-terminal-export-linux-a1'),runtime=str(base/'runtime-terminal-export-linux-a1'),output=str(base/'readbacks'/name))
live_runtime=base/'runtime-terminal-recognition-sdk-a1'
assert live_runtime.is_dir()
job['protected_runtimes']=sorted(set(job['protected_runtimes']+[str(live_runtime)]))
job['limits']['whole_wall_seconds']=25200
job['limits']['physical_free_floor_bytes']=2*1024**3
for key in ('build','runtime','output'):assert not Path(job['paths'][key]).exists(),key
write(control/'native-job.json',job)
plan=dict(kind='timelearner_native_canonical_preparation',schema_version=1,workspace=str(base),
    source=dict(path=str(source),commit=rootsha,namespace=binding(control/'namespace.json')),cohort=binding(control/'cohort.json'),
    native_job=binding(control/'native-job.json'),prior_bindings=[],external_output=str(base/'readbacks'/(name+'-prepared')),
    native_tool=dict(path=str(source),commit=rootsha),require_fresh_build=True)
write(control/'canonical-plan.json',plan)
request=json.loads((previous/'canonical-request.json').read_bytes())
request.update(job_id=name+'-canonical',tool_commit=rootsha)
request['operation']['plan']=binding(control/'canonical-plan.json')
write(control/'canonical-request.json',request)
(control/'source-delivery.json').write_bytes((base/'git-transfers/terminal-export-linux-a1/delivery.json').read_bytes())
operator=sys.stdin.buffer.read(65537);assert 0<len(operator)<=65536;(control/'prepare-launch.py').write_bytes(operator)
(control/'PLAN.ru.md').write_text('Isolated Elder Linux SDK/native108 with Rootbd9/Pulse1c8/Rdk561. Preserve all86 A4 cases plus8 real terminal-over-recovery exports and14 existing recovery-package tests. No active scientific runtime/source touched. Original Classic timeout fully archived and worker slot released. Two compiler jobs,8GiB native,2GiB disk reservation,2GiB actual free-space floor; unchanged capacity registry. New export checks do not change scientific algorithm or tolerances. No scientific convergence/admission claim.\n',encoding='utf-8')

(repo/'.gitattributes').write_text('* -text\n')
git(repo,'init','-q');git(repo,'config','user.name','TimeLearner Agent');git(repo,'config','user.email','timelearner@local');git(repo,'add','-f','.');git(repo,'commit','-qm','Declare native108 Linux terminal export and original recovery regression cohort')
assert source_closure(source)['root']==dict(head=rootsha,status='')
assert sum(x.startswith('RdkIntegralXml/') for x in ids)==4 and sum(x.startswith('RdkXmlStorage/') for x in ids)==4
print(json.dumps(dict(prepared=True,started=False,job=name,controls=git(repo,'rev-parse','HEAD').decode().strip(),source=str(source),root=rootsha,namespace_files=len(namespace),cases=len(ids),canonical_request=str(control/'canonical-request.json'),native_job=str(control/'native-job.json'),live_runtime_protected=str(live_runtime),reservation_available=reservation_state.get('available'),reason_not_started='prepared_only; dispatch through existing owned canonical and native workers',scientific_verdict=None)))
