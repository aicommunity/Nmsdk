from pathlib import Path
import base64, hashlib, json, os, subprocess, sys

base=Path('C:/Projects/TimeLearnerWorker')
transfer=base/'git-transfers/frozen-physical-model-evaluation-win-a2'
payload_path=transfer/'git-delivery.json'
payload=json.loads(payload_path.read_bytes())
root_sha='28f748a17c9ff870790c263d563ad268c77219f1'
pulse_sha='5f8b281fc1d679ae7927f7ad7410d3ff675a522a'
assert payload['root']==root_sha and payload['pulse']==pulse_sha
assert len(payload['selected_cpp_tests'])==248 and payload['namespace_files']==len(payload['namespace'])
source=base/'source-frozen-physical-model-evaluation-win-a2'
controls=base/'controls/frozen-physical-model-evaluation-win-a2'
assert not source.exists() and not controls.exists()
env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
os.environ.update(env);sys.dont_write_bytecode=True
def git(repo,*args,data=None):
    return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(repo),*args],
        input=data,stderr=subprocess.PIPE,timeout=120,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
def raw_json(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode('utf-8')
def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
roles=[r['role'] for r in payload['records'] if r['role']!='root']
for record in payload['records']:
    role=record['role'];repo=source if role=='root' else source/role
    assert repo.is_relative_to(base) and (not repo.exists() or (repo.is_dir() and not list(repo.iterdir())))
    repo.mkdir(parents=True,exist_ok=True);git(repo,'init','-q')
    raw=base64.b64decode(record['git_pack_base64'],validate=True)
    assert len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256']
    pack=transfer/record['filename'];pack.write_bytes(raw)
    with pack.open('rb') as stream:
        subprocess.run(['git','-C',str(repo),'index-pack','--stdin','--promisor'],stdin=stream,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=120)
    del raw
    (repo/'.git/shallow').write_text(record['commit']+'\n',encoding='utf-8',newline='\n')
    for key,value in [('core.autocrlf','false'),('core.eol','lf'),('core.filemode','false'),('core.longpaths','true'),
        ('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true'),
        ('gc.auto','0'),('maintenance.auto','false')]:git(repo,'config',key,value)
    files=[]
    for name,item in payload['namespace'].items():
        belongs=(not any(name.startswith(r+'/') for r in roles)) if role=='root' else name.startswith(role+'/')
        if belongs:
            relative=name if role=='root' else name[len(role)+1:]
            assert not any(p in ('.','..','.git') for p in Path(relative).parts)
            pattern=''.join(('\\'+c) if c in '\\*?[]!' else c for c in relative)
            files.append('/'+pattern)
    assert len(files)==record['file_count']
    git(repo,'sparse-checkout','init','--no-cone')
    git(repo,'sparse-checkout','set','--no-cone','--stdin',data=('\n'.join(files)+'\n').encode('utf-8'))
    git(repo,'checkout','--detach',record['commit'])
    assert git(repo,'rev-parse','HEAD').decode().strip()==record['commit']
    assert not git(repo,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()

for name,record in payload['namespace'].items():
    path=source/name
    assert path.is_file() and not path.is_symlink() and not path.is_junction(),name
    assert path.stat().st_size==record['bytes'] and digest(path)==record['sha256'],name
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
closure=source_closure(source)
assert closure['root']['head']==root_sha and closure['Libraries/Nmsdk-PulseLib']['head']==pulse_sha
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
namespace_raw=raw_json(payload['namespace'])
namespace_blob=git(source,'hash-object','-w','--stdin',data=namespace_raw).decode().strip()
prior=base/'requests/windows-rejected-search-full-sdk-build-a1/specification.json'
spec=json.loads(prior.read_bytes())
spec.update(source_root=str(source),source_commit=root_sha,namespace_git_blob=namespace_blob,
    expected_source_files=len(payload['namespace']),build_root=str(base/'build-frozen-physical-model-evaluation-win-a2'),
    runtime_root=str(base/'runtime-frozen-physical-model-evaluation-win-a2'),
    output_root=str(base/'jobs/windows-frozen-physical-model-evaluation-sdk-build-a2'),
    worker_sha256=digest(profile/'sdk-build.py'),
    profile_sha256={n:digest(profile/n) for n in ('vcpkg.json','triplets/x64-windows-tl.cmake')})
assert digest(Path(spec['installed_dependencies'])/'vcpkg/status')==spec['installed_status_sha256']
assert all(not Path(spec[k]).exists() for k in ('build_root','runtime_root','output_root'))
spec_raw=raw_json(spec);spec_blob=git(source,'hash-object','-w','--stdin',data=spec_raw).decode().strip()
controls.mkdir(parents=True);git(controls,'init','-q')
for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',key,value)
(controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
(controls/'namespace.json').write_bytes(namespace_raw)
(controls/'build-specification.json').write_bytes(spec_raw)
excluded_id='NativeJobSourceTransport/SymlinkSourceCannotReplaceTheOwnedSnapshot'
excluded_path='Tests/Integration/Libraries/Test_PulseLib_NativeJobSource.cpp'
excluded_raw=(source/excluded_path).read_text(encoding='utf-8')
assert excluded_raw.count('#ifndef Q_OS_WIN')==1
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
conditional=excluded_raw.split('#ifndef Q_OS_WIN',1)[1].split('#endif',1)[0]
assert _literal_cases(conditional.encode())[0]==[excluded_id]
windows_ids=[case for case in payload['selected_cpp_tests'] if case!=excluded_id]
assert len(windows_ids)==247 and excluded_id in payload['selected_cpp_tests']
platform_exclusions=[dict(id=excluded_id,path=excluded_path,
    source_sha256=payload['namespace'][excluded_path]['sha256'],condition='#ifndef Q_OS_WIN',
    reason='not_compiled_on_windows',coverage_attested=False)]
(controls/'cohort.json').write_bytes(raw_json(dict(kind='timelearner_windows_literal_cpp_cohort',schema_version=1,
    expected_test_ids=windows_ids,platform_exclusions=platform_exclusions,count=len(windows_ids),
    excluded_scope='Legacy TEST_F fixtures; physical full matrix and scientific-worker admission remain separate.')))
records=[{k:r[k] for k in ('role','commit','filename','bytes','sha256','file_count')} for r in payload['records']]
(controls/'git-delivery.json').write_bytes(raw_json(dict(kind=payload['kind'],schema_version=1,
    root=root_sha,pulse=pulse_sha,namespace_files=len(payload['namespace']),records=records)))
(controls/'prepare-sdk.py').write_bytes(Path(__file__).read_bytes())
(controls/'PLAN.ru.md').write_text('Fresh private Windows SDK for the same Root/Pulse and declared247 native cases; fresh owner Init and typed-error fixture correction only; Linux numerical integration remains pending. Original C:/Projects/Nmsdk and all existing runtimes remain untouched. Sources are exact Git projections, no copied working code or model data. Build via unchanged production owned Windows backend: Release, one compiler job,4GiB committed Job memory,7200s wall,32processes. VSCMD_SKIP_SENDTELEMETRY remains explicit. Build alone grants no test PASS or scientific-worker admission. Preserve any descendants_remaining failure; independent closed-build audit/targeted corrected DATA fixtures and subsequent native247 gate and Linux acceptance remain required.\n',encoding='utf-8',newline='\n')
git(controls,'add','-f','.');git(controls,'commit','-qm','Declare exact Windows physical model DATA SDK and247-case declared inventory')
assert git(controls,'rev-parse','HEAD:build-specification.json').decode().strip()==spec_blob
assert git(controls,'rev-parse','HEAD:namespace.json').decode().strip()==namespace_blob
command="Import-Module '"+str(profile/'GitPreparation.psm1').replace("'","''")+"' -Force -DisableNameChecking; Test-PreparedSdk -SourceRoot '"+str(source)+"' -RootCommit '"+root_sha+"' -NamespaceBlob '"+namespace_blob+"' -ExpectedFiles "+str(len(payload['namespace']))+" -ExpectedRepositories 8 | ConvertTo-Json -Depth 7 -Compress"
encoded=base64.b64encode(command.encode('utf-16le')).decode()
verified=json.loads(subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-EncodedCommand',encoded],
    timeout=180,creationflags=subprocess.CREATE_NO_WINDOW).decode('utf-8-sig'))
(controls/'verified-sdk.json').write_bytes(raw_json(verified));git(controls,'add','verified-sdk.json');git(controls,'commit','-qm','Record physical source namespace and exact Git closure verification')
result=dict(prepared=True,started=False,source=str(source),root=root_sha,pulse=pulse_sha,
    namespace_files=len(payload['namespace']),namespace_blob=namespace_blob,specification_blob=spec_blob,
    controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),controls=str(controls),
    launch_script=str(profile/'launch-sdk-build.ps1'),attempt='windows-frozen-physical-model-evaluation-sdk-build-a2',
    expected_cpp_tests=len(windows_ids),verification=verified,build_specification=spec,scientific_worker_admitted=False)
(transfer/'preparation.json').write_bytes(raw_json(result))
print(json.dumps(result))
