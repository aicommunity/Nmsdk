from pathlib import Path
import sys,json,subprocess,hashlib,tarfile,io,ctypes as C
from ctypes import wintypes as W
from xml.etree import ElementTree as ET
sys.dont_write_bytecode=True
base=Path('C:/Projects/TimeLearnerWorker');source=base/'source-fixture-identity-root-win-a1'
compiled_source=base/'source-fixture-identity-windows-a2';parent='818dd80aa9c0a311ab3fae314449600f7edbc29f'
out=base/'jobs/windows-domain-fixture-native-a6';runtime=base/'runtime-fixture-identity-windows-a2'
sys.path.insert(0,str(compiled_source))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.response_domain_evidence import audit_response_domain_file

def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def git(p,*a):return subprocess.check_output(['git','-C',str(p),*map(str,a)],creationflags=0x08000000)
def sha(data):return hashlib.sha256(data).hexdigest()
def inventory(folder):return {p.relative_to(folder).as_posix():{'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in folder.rglob('*') if p.is_file()}
assert git(source,'rev-parse','HEAD').decode().strip()==parent
terminal=load(out/'terminal.json');plan=load(out/'prepared-plan.json')
assert terminal['passed'] is True and terminal['groups_finished']==9 and terminal['expected_cases']==18
assert terminal['scientific_worker_admitted'] is False and terminal['whole_plan_complete'] is False
closure=source_closure(compiled_source);assert closure==load(out/'source-before.json')==load(out/'source-after.json')
assert closure['root']=={'head':parent,'status':''}
for name,record in closure.items():
 assert record['status']==''
 if name!='root':assert record['head']==record['recorded_gitlink']
for name in ['runtime-a6','runtime-windows-assigned-sdk-a1',runtime.name]:
 assert terminal['runtime_inventories_unchanged'][name] is True
 assert inventory(base/name)==load(out/(name+'-before.json'))==load(out/(name+'-after.json'))
api=_Windows();kernel=C.WinDLL('kernel32',use_last_error=True)
op=kernel.OpenJobObjectW;op.argtypes=(W.DWORD,W.BOOL,W.LPCWSTR);op.restype=W.HANDLE
closures=[];groups=[];observed=[];loaded=[]
for group in plan['groups']:
 label=group['label'];g=load(out/(label+'-result.json'));p=load(out/label/'process/result.json');request=load(out/label/'process/request.json')
 assert g['execution']=='completed' and g['validity']=='valid' and g['assertion_status']=='passed'
 assert p['execution']=='completed' and p['validity']=='valid' and p['returncode']==0 and p['all_processes_closed'] is True
 assert p['cooperative_capture']=='completed' and p['runtime_provenance']=='loaded_files_captured'
 assert p['job_name']==request['job_name']
 C.set_last_error(0);handle=op(4,False,p['job_name'])
 if handle:
  try:assert api.pids(handle)==[]
  finally:api.close(handle)
  state='empty'
 else:assert C.get_last_error()==2;state='absent'
 closures.append({'label':label,'job_name':p['job_name'],'kernel_state':state})
 xml=ET.parse(out/label/'native.xml').getroot();cases=list(xml.iter('testcase'))
 ids=[c.get('classname')+'/'+c.get('name') for c in cases]
 assert len(ids)==len(set(ids)) and set(ids)==set(group['expected_test_ids'])
 assert all(c.get('status')=='run' and c.get('result')=='completed' and c.find('skipped') is None and c.find('failure') is None and c.find('error') is None for c in cases)
 observed+=ids;groups.append({'label':label,'ids':ids,'runtime_fingerprint':p.get('runtime_fingerprint'),'cooperative_capture':p['cooperative_capture']})
 identity=load(out/label/'process/owned-process.json');ready=load(out/label/'process/capture-ready.json');ack=load(out/label/'process/capture-ack.json')
 assert identity['job_name']==p['job_name'] and identity['suspended_until_limits_applied'] is True
 assert identity['runtime_fingerprint']==load(out/(label+'-runtime.json'))['runtime_fingerprint']
 assert ready['schema_version']==ack['schema_version']==2 and ready['pid']==ack['pid']==identity['pid'] and ready['creation_filetime']==ack['creation_filetime']==identity['creation_filetime']
 limits=load(out/label/'process/limits-before-exec.json');assert limits['memory_bytes']==3221225472 and limits['maximum_processes']==1
 actual=load(out/label/'process/loaded-files.json');boundary=load(out/label/'process/boundary-loaded-files.json')
 assert len(actual)==p['observed_module_files'] and actual==boundary and actual
 for item in actual:
  f=Path(item['path']);assert f.stat().st_size==item['size'] and sha(f.read_bytes())==item['sha256']
 loaded.append({'label':label,'files':len(actual),'pid':identity['pid'],'creation_filetime':identity['creation_filetime']})
assert len(observed)==len(set(observed))==18
readers=[]
for packet in sorted(out.glob('*/native/*.domains.json')):
 readers.append({'path':packet.relative_to(out).as_posix(),'audit':audit_response_domain_file(packet)})
assert len(readers)==4,readers
files={}
for f in out.rglob('*'):
 if f.is_file():files['attempt-a6/'+f.relative_to(out).as_posix()]=f.read_bytes()
for f in base.glob('windows-domain-fixture-native-a6*'):
 if f.is_file():files['launch/'+(f.name+'.txt' if f.suffix in ('.py','.cmd') else f.name)]=f.read_bytes()
files['postclosure-domain-reader.json']=(json.dumps({'reader_root':parent,'readers':readers,'fcc_reader_root_matched':False,'diagnostic_only':True},indent=2)+'\n').encode()
sourcefiles=['Tests/Integration/Libraries/CMakeLists.txt','Tests/Integration/Libraries/Test_PulseLib_NativeExecution.cpp','Tests/Integration/Support/ConsoleLikeInit.cpp','Scripts/StructTrain/TimeLearner/windows_process.py','Scripts/StructTrain/TimeLearner/native_gate.py','Scripts/StructTrain/TimeLearner/response_domain_evidence.py']
sourcefiles+=['Libraries/Nmsdk-PulseLib/Core/TimeLearner/'+n for n in ['NativeResponseDomainCapture.h','ResponseDomainEvidenceJson.h','ResponseDomainEvidenceJson.cpp','ProbeEvidenceJson.h','ProbeEvidenceJson.cpp','NativeProbe.h','NativeProbe.cpp','ProbeObservation.h','ProbeObservation.cpp','MeasuredResponse.h','MeasuredResponse.cpp','ResponseDomainAssociation.h','ResponseDomainAssociation.cpp','NumericChecks.h']]
files['postclosure-source-hashes.json']=(json.dumps({n:{'bytes':(compiled_source/n).stat().st_size,'sha256':sha((compiled_source/n).read_bytes())} for n in sourcefiles},indent=2)+'\n').encode()
files['closed-build/CMakeCache.txt']=(base/'build-fixture-identity-windows-a2/CMakeCache.txt').read_bytes()
verification={'kind':'windows_native_domain18_scoped_acceptance','root':parent,'pulse':plan['pulse'],'terminal':terminal,'source_closure':closure,'kernel_jobs':closures,'groups':groups,'actual_module_capture':loaded,'cases':18,'domain_reader_checks':4,'reader_root':parent,'fcc_reader_root_matched':False,'source_hash_capture_scope':'postclosure readback, not retroactive pre-execution attestation','all_three_runtime_inventories_unchanged':True,'new_build_performed':False,'prior_failed_attempts_reclassified':False,'scientific_worker_admitted':False,'whole_plan_complete':False}
task_script="$ProgressPreference='SilentlyContinue';$s=New-Object -ComObject Schedule.Service;$s.Connect();$t=$s.GetFolder('\\').GetTask('TimeLearner-WindowsDomainFixtureNative-A6-20261108');@{task_state=$t.State;running_count=@($t.GetInstances(0)).Count;last_result=$t.LastTaskResult}|ConvertTo-Json -Compress"
task_state=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',task_script],creationflags=0x08000000))
assert task_state['task_state']==3 and task_state['running_count']==0 and task_state['last_result']==0
verification['task_closure']=task_state
files['publication-verification.json']=(json.dumps(verification,indent=2)+'\n').encode();files['publisher-source.txt']=Path(__file__).read_bytes()
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:xz',preset=3) as archive:
 for name,data in sorted(files.items()):
  info=tarfile.TarInfo(name);info.size=len(data);archive.addfile(info,io.BytesIO(data))
raw=buffer.getvalue()
bundle={'kind':'compact_windows_native_domain18_evidence','root':parent,'archive_bytes':len(raw),'archive_sha256':sha(raw),'members':{n:{'bytes':len(v),'sha256':sha(v)} for n,v in files.items()}}
prefix='Reports/StructTrain/TimeLearner/s07-windows-domain-native18-a6'
payloads={prefix+'/primary.tar.xz':raw,prefix+'/bundle.json':(json.dumps(bundle,indent=2)+'\n').encode(),prefix+'/publication-verification.json':files['publication-verification.json']}
repo = base/'evidence/windows-domain-fixture-native18-a6'
assert not repo.exists()
git(base, 'init', '--quiet', repo)
for p in (source/'.git/objects/pack').glob('*.pack'):
    with p.open('rb') as stream:
        subprocess.run(['git', '-C', str(repo), 'index-pack', '--stdin', '--promisor'],
                       stdin=stream, stdout=subprocess.PIPE, check=True, creationflags=0x08000000)
(repo/'.git/shallow').write_text(parent+'\n')

def command(*a, data=None):
    return subprocess.check_output(['git', '-C', str(repo), *a], input=data, creationflags=0x08000000).decode().strip()

def tree(previous, changes):
    entries = {}
    if previous:
        for entry in git(repo, 'ls-tree', '-z', previous).split(b'\0'):
            if entry:
                header, name = entry.split(b'\t', 1); mode, kind, oid = header.decode().split()
                entries[name.decode()] = (mode, kind, oid)
    groups = {}
    for name, value in changes.items():
        first, sep, last = name.partition('/')
        if sep: groups.setdefault(first, {})[last] = value
        else: entries[first] = ('100644', 'blob', command('hash-object', '-w', '--stdin', data=value))
    for name, sub in groups.items():
        old = entries.get(name)
        entries[name] = ('040000', 'tree', tree(old[2] if old else None, sub))
    return command('mktree', '-z', '--missing', data=b''.join((mode+' '+kind+' '+oid+'\t'+name).encode()+b'\0'
                   for name, (mode, kind, oid) in sorted(entries.items())))

commit = command('-c', 'user.name=Codex', '-c', 'user.email=codex@openai.com', 'commit-tree',
    tree(command('rev-parse', parent+'^{tree}'), payloads), '-p', parent,
    data=b'Accept scoped Windows native domain18 gate with actual module capture and unchanged runtime\n')
command('update-ref', 'refs/heads/evidence', commit)
print(json.dumps({'commit': commit, 'parent': parent, 'repository': str(repo), 'members': len(files),
                  'archive_bytes': len(raw), 'archive_sha256': bundle['archive_sha256'], 'prefix': prefix}))
