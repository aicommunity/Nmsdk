from pathlib import Path
import sys,os,subprocess,json,hashlib,unittest
base=Path('C:/Projects/TimeLearnerWorker')
source=base/'source-common-window-contract-a2'
sha='4e06c53331abe152ac20a05b9c9565c53d62890f'
pack=base/'git-transfers/common-window-a1/root-code.pack'
assert pack.stat().st_size==5766785 and hashlib.sha256(pack.read_bytes()).hexdigest()=='e3e4fe063e49b4c01a7e9e8fb403b5b1bbeb32b815dae3cfc675b612b085902e'
assert not source.exists()
env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',PYTHONDONTWRITEBYTECODE='1')
os.environ.update(env);sys.dont_write_bytecode=True
def git(*args,data=None):
    return subprocess.check_output(['git','-c','submodule.recurse=false','-C',str(source),*args],input=data,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)
source.mkdir();git('init','-q')
with pack.open('rb') as stream:
    subprocess.run(['git','-C',str(source),'index-pack','--stdin','--promisor'],stdin=stream,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,check=True,timeout=120)
(source/'.git/shallow').write_text(sha+'\n')
for key,value in [('core.autocrlf','false'),('core.repositoryformatversion','1'),('extensions.partialClone','origin'),('remote.origin.promisor','true'),('gc.auto','0'),('maintenance.auto','false')]:git('config',key,value)
git('sparse-checkout','init','--no-cone');git('sparse-checkout','set','--no-cone','--stdin',data=b'/*\n!/Docs/\n!/Reports/\n');git('checkout','--detach',sha)
assert not git('status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip()
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner import validation,windows_process
from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,runtime_content_identity,digest_json
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
snapshot=_source_snapshot(source,sha)
name='windows-common-window-contract-a1';output=base/'jobs'/name;output.mkdir(exist_ok=False)
module='Scripts.StructTrain.TimeLearner.tests.test_common_window_analysis'
ids=[test.id() for test in validation._tests(unittest.defaultTestLoader.loadTestsFromName(module))]
assert len(ids)==9 and not any('_FailedTest' in value for value in ids)
suite=dict(kind='timelearner_python_validation_suite',schema_version=1,suite_id=name,package_fingerprint=validation.package_fingerprint(),modules=[module],expected_test_ids=ids,fixtures={})
validation.preflight(suite,{})
def write(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:json.dump(value,stream,indent=2);stream.write('\n')
write(output/'suite.json',suite);write(output/'source-before.json',snapshot)
context=base/'source-4b4f32262-a4'
context_before=source_closure(context)
write(output/'sdk-context-before.json',context_before)
backend=file_record(Path(windows_process.__file__))
runtime=dict(schema_version=2,windows_source_root=str(context),source_closure=context_before,
    executable=file_record(Path(sys.executable)),app_ini=file_record(output/'suite.json'),compiler=file_record(Path(sys.executable)),
    resolved_libraries=[file_record(p) for p in Path(sys.executable).parent.glob('*.dll')],loaded_process_files=None,
    windows_backend=backend,build_flags=dict(role='Python DATA contracts only; immutable legacy SDK context is read, no C++ model run',windows_backend_sha256=backend['sha256']),
    loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
runtime['runtime_identity']=runtime_content_identity(runtime);runtime['runtime_fingerprint']=digest_json(runtime['runtime_identity'])
write(output/'runtime.json',runtime)
result=windows_process.execute(runtime,['-X','utf8','-B','-m','Scripts.StructTrain.TimeLearner.validation',str(output/'suite.json'),'--output',str(output/'validation')],
    source,output/'process',memory_bytes=512*1024**2,maximum_processes=1,maximum_wall_seconds=180,
    lock_file=base/'common-window-validation.lock')
write(output/'source-after.json',_source_snapshot(source,sha));write(output/'sdk-context-after.json',source_closure(context))
assert json.loads((output/'source-before.json').read_bytes())==json.loads((output/'source-after.json').read_bytes())
assert json.loads((output/'sdk-context-before.json').read_bytes())==json.loads((output/'sdk-context-after.json').read_bytes())
validation_result=json.loads((output/'validation/result.json').read_bytes()) if (output/'validation/result.json').exists() else None
terminal=dict(kind='timelearner_windows_common_window_contract',schema_version=1,source=sha,process=result,
    validation=validation_result,expected_tests=9,source_unchanged=True,sdk_context_unchanged=True,
    numerical_models_executed=False,scientific_worker_admitted=False,
    operation_passed=result['execution']=='completed' and result['validity']=='valid' and result['all_processes_closed'] and
        validation_result is not None and validation_result['assertion_status']=='passed',
    scientific_verdict=None,whole_plan_complete=False)
write(output/'terminal.json',terminal)
print(json.dumps(terminal))
