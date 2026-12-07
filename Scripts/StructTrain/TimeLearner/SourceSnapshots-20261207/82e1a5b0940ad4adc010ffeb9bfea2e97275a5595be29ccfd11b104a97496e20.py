from pathlib import Path
import hashlib,importlib.util,json,os,subprocess,sys

sys.dont_write_bytecode=True
base=Path('C:/Projects/TimeLearnerWorker')
source=base/'source-frozen-physical-model-evaluation-win-a2'
sha='28f748a17c9ff870790c263d563ad268c77219f1'
original=base/'jobs/windows-frozen-physical-model-evaluation-sdk-build-a2'
initial=base/'controls/frozen-physical-model-evaluation-win-a2'
profile=source/'Scripts/StructTrain/TimeLearner/workers/windows-vs2026'
action=sys.argv[1];assert action in ('audit','native')
env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',PYTHONDONTWRITEBYTECODE='1')
def git(repo,*args,data=None):
    return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(repo),*args],
        input=data,stderr=subprocess.PIPE,timeout=90,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
def digest(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def raw(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode('utf-8')
assert git(source,'rev-parse','HEAD').decode().strip()==sha
assert not git(source,'status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
for name in ('sdk-build.py','audit-closed-build.py','validate-native.py'):
    assert (profile/name).read_bytes()==git(source,'show','HEAD:Scripts/StructTrain/TimeLearner/workers/windows-vs2026/'+name)
terminal_path=original/'terminal.json'
if not terminal_path.is_file():
    print(json.dumps(dict(prepared=False,reason='original_build_not_terminal',action=action)));raise SystemExit(0)
terminal=json.loads(terminal_path.read_bytes());result=json.loads((original/'build-result.json').read_bytes())
module=importlib.util.spec_from_file_location('production_closed_build_checks',profile/'audit-closed-build.py')
checks=importlib.util.module_from_spec(module);module.loader.exec_module(checks)
kernel=checks.verify_original_kernel(json.loads((original/'build-process/owned-process.json').read_bytes()))
assert result['all_processes_closed'] is True and result['returncode']==0 and result['validity']=='valid',result
if terminal['build_accepted'] is not False or result['execution']!='descendants_remaining':
    print(json.dumps(dict(prepared=False,reason='inspect_outcome_before_selecting_dedicated_negative_build_auditor',terminal=terminal,result=result,kernel=kernel)))
    raise SystemExit(0)
build_spec=json.loads((initial/'build-specification.json').read_bytes())
if action=='audit':
    name='windows-frozen-physical-model-evaluation-closed-build-audit-a2'
    controls=base/'controls/frozen-physical-model-evaluation-audit-win-a2'
    spec=json.loads((base/'requests/windows-rejected-search-closed-build-audit-a1/specification.json').read_bytes())
    records={}
    for folder,children,files in os.walk(original,followlinks=False):
        for entry in (*children,*files):
            p=Path(folder)/entry;assert not p.is_symlink() and not p.is_junction()
        for entry in files:
            p=Path(folder)/entry;records[p.relative_to(original).as_posix()]=digest(p)
    targets={name:digest(Path(build_spec['runtime_root'])/name) for name in ('NeuroModelerConsole.exe','Test_PulseLib_StorageComponents.exe')}
    spec.update(source_root=str(source),source_commit=sha,namespace_git_blob=build_spec['namespace_git_blob'],
        expected_source_files=4646,original_build_output=str(original),runtime_root=build_spec['runtime_root'],
        installed_dependencies=build_spec['installed_dependencies'],output_root=str(base/'jobs'/name),
        worker_sha256=digest(profile/'audit-closed-build.py'),original_records=records,expected_targets=targets)
    worker='audit-closed-build.py'
else:
    audit=base/'jobs/windows-frozen-physical-model-evaluation-closed-build-audit-a2'
    assert json.loads((audit/'terminal.json').read_bytes())['audit_passed'] is True
    proof=json.loads((audit/'audit.json').read_bytes());assert proof['source_commit']==sha
    assert proof['compiled_tests_executed'] is False and proof['verified_source_files']==4646
    name='windows-frozen-physical-model-evaluation-data7-a2'
    controls=base/'controls/frozen-physical-model-evaluation-data7-win-a2'
    spec=json.loads((base/'requests/windows-rejected-search-diagnostic19-a1/specification.json').read_bytes())
    ids=json.loads(git(initial,'show','HEAD:cohort.json'))['expected_test_ids']
    assert len(ids)==len(set(ids))==247
    cohort=json.loads(git(initial,'show','HEAD:cohort.json'))
    assert cohort['count']==247 and len(cohort['platform_exclusions'])==1
    assert cohort['platform_exclusions'][0]['id']=='NativeJobSourceTransport/SymlinkSourceCannotReplaceTheOwnedSnapshot'
    assert cohort['platform_exclusions'][0]['condition']=='#ifndef Q_OS_WIN'
    assert 'CapacitanceContexts/DuplicateCProposalsDoNotStartAnotherResistancePass' in ids
    assert 'CapacitanceContexts/EqualScalarsCannotSuppressADifferentNativePreviewModel' in ids
    assert 'BoundedTrainingBudgetBoundary/OddProbeRemainderCannotFundANewCandidatePairOrItsEdit' in ids
    ids=[case for case in ids if case.startswith('NativePhysicalModelData/')]
    assert len(ids)==len(set(ids))==7
    spec.update(source_root=str(source),source_commit=sha,closed_build_audit=str(audit),
        runtime_root=build_spec['runtime_root'],cmake_cache=str(Path(build_spec['build_root'])/'CMakeCache.txt'),
        output_root=str(base/'jobs'/name),expected_test_ids=ids,maximum_wall_seconds=3600,
        worker_sha256=digest(profile/'validate-native.py'),
        audit_records={p.relative_to(audit).as_posix():digest(p) for p in audit.iterdir() if p.is_file()})
    assert spec['process_limits']==dict(memory_bytes=3*1024**3,maximum_processes=32)
    worker='validate-native.py'
assert not controls.exists() and not Path(spec['output_root']).exists()
controls.mkdir(parents=True);git(controls,'init','-q')
for key,value in [('user.name','TimeLearner Agent'),('user.email','timelearner@local'),('core.autocrlf','false')]:git(controls,'config',key,value)
(controls/'.gitattributes').write_text('* -text\n',encoding='utf-8',newline='\n')
data=raw(spec);(controls/'specification.json').write_bytes(data)
(controls/'original-build-kernel.json').write_bytes(raw(kernel))
(controls/'prepare.py').write_bytes(Path(__file__).read_bytes())
(controls/'SCOPE.txt').write_text('Targeted7 physical-model DATA fixtures only, including3 corrected Init/typed-error cases and4 prior roundtrip/negative regressions. Full247 failed9/skipped8 remains separately unaccepted. No classifier, convergence or full-platform admission inferred. Python8 and separate Console DATA evaluation still required.\n',encoding='utf-8')
git(controls,'add','-f','.');git(controls,'commit','-qm','Pin '+action+' of the exact Windows timing-neighbourhood SDK')
blob=git(source,'hash-object','-w','--stdin',data=data).decode().strip()
assert blob==git(controls,'rev-parse','HEAD:specification.json').decode().strip()
prepared=dict(prepared=True,started=False,action=action,attempt=name,source=str(source),source_commit=sha,
    specification_blob=blob,controls=str(controls),controls_commit=git(controls,'rev-parse','HEAD').decode().strip(),
    worker_name=worker,launch_script=str(profile/'launch-sdk-build.ps1'),kernel=kernel,
    original_build_accepted=False,original_execution='descendants_remaining',
    scientific_worker_admitted=False,expected_cpp_tests=7 if action=='native' else 0)
(base/'git-transfers/frozen-physical-model-evaluation-win-a2'/('prepared-'+action+'.json')).write_bytes(raw(prepared))
print(json.dumps(prepared))
