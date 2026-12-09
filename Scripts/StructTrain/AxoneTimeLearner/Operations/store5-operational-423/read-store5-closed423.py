"""Read the original closed Store417/observer418 once; never launch a Native."""
import ast
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
import winreg

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'store5-closed423-source-01'
PREFLIGHT = '--preflight' in sys.argv[1:]
TAG = 'store5-closed423-preflight' if PREFLIGHT else 'store5-closed423'
OWNER = C/(TAG+'-owner-01')
OUT = D/('Reviews/'+TAG+'-01')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime


def load(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec);sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def ref(path):
    return dict(path=str(path),**record(path))


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name'];assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    assert Path(__file__).read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_original_closed_store5_operational_reader' and policy['schema_version'] == 1
    assert policy['actual_reading_allowed'] is True and policy['models_allowed'] is False
    assert policy['compiler_allowed'] is False and policy['automatic_native_retry_allowed'] is False
    assert policy['full_P8_accepted'] is False and policy['maximum_wait_seconds'] == 172800
    assert policy['preflight_limits'] == dict(memory_bytes=512*1024**2,maximum_processes=16,maximum_wall_seconds=1800)
    assert policy['reader_limits'] == dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=187200)
    assert record(OWN/'native417-protocol.json') == policy['native_policy_record']
    assert (OWN/'native417-protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',
        '257904947421d89ebac1c98b03de223c5885d1f6:Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-first-durable-store5-native-v1.json')
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\FileSystem') as key:
        assert winreg.QueryValueEx(key,'LongPathsEnabled') == (1,winreg.REG_DWORD)
    prefix = 'Scripts.StructTrain.AxoneTimeLearner.'
    for name in ('joint_calibration_observation','joint_calibration_series','native_threshold_proposal_reading',
                 'native23_calibration_reading','durable_arbor_store_reading','durable_store_case_reading',
                 'readiness21_closed_reading','scoped_native_process_reading','store5_archive_reading','native_kernel_witness'):
        load(prefix+name,OWN/(name+'.py'))
    module = sys.modules[prefix+'store5_archive_reading']
    kernel = sys.modules[prefix+'native_kernel_witness']
    accepted = module.bound(policy['reader_qualification_owner'],1024**2)
    proof = module.bound(policy['reader_qualification_proof'],1024**2)
    assert accepted['finished'] and accepted['complete'] and natural(accepted['owned_job'])
    assert accepted['verification'] == policy['reader_qualification_proof'] and proof['complete']
    assert proof['source_tests'] == dict(tests_run=1,failures=0,errors=0,skipped=0)
    assert proof['retained_previous_source_tests'] == 11 and proof['reused_archive_primitives_AST_identical'] == 10
    assert proof['prior_test_and_production_bytes_unchanged'] and proof['actual_closed_runtime397_read_only_bound']
    for name in policy['qualified_reader_modules']:
        assert (OWN/name).read_bytes() == git(GIT,CACHE,'show',
            '3ac76dc98329add901a867baf29ae702ead54c88:Scripts/StructTrain/AxoneTimeLearner/'+name)
    assert record(OWN/'native_kernel_witness.py') == policy['kernel_module_record']
    native = read(OWN/'native417-protocol.json');module.declaration(native)
    assert module.artifact_binding(native)['complete']
    runtime = module.bound(native['runtime_manifest'],1024**2)
    verify_runtime(runtime);assert source_closure(SDK) == runtime['source_closure']
    observer_source = module.bound(policy['observer_source_descriptor'],1024**2)
    assert observer_source['root_commit'] == policy['observer_source_root']
    assert observer_source['bin_commit'] == policy['observer_source_bin']
    observer_dir = Path(policy['observer_source_descriptor']['path']).parent
    for row in observer_source['files']:
        path = observer_dir/row['name']
        assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',observer_source['root_commit']+':'+row['workspace_path'])
    entry = policy['observer_entry']
    assert record(entry['path']) == {k:entry[k] for k in ('bytes','sha256')}
    assert Path(entry['path']).read_bytes() == git(GIT,CACHE,'show',policy['observer_source_root']+':'+
        'Scripts/StructTrain/AxoneTimeLearner/Operations/store5-witness-418/observe-store5-418.py')
    return own,policy,native,module,kernel


def terminal(path,module):
    path = Path(path)
    if not path.is_file():return None
    try:
        before = module.record(path);value = module.read(path,1024**2)
        if module.record(path) != before or value.get('finished') is not True:return None
        return value
    except (OSError,ValueError,json.JSONDecodeError):
        # A writer may have created its final file but not finished writing it.
        # The retained original kernel handle determines whether it is still live.
        return None


def progress(value):
    raw = (json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode()
    assert len(raw) <= 16384
    path = OUT/'progress.next.json';path.write_bytes(raw);path.replace(OUT/'progress.json')


def wait_originals(policy,module,kernel,*,preflight=False):
    start = time.monotonic();last_progress = start
    samples = []
    with ExitStack() as stack:
        handles = {}
        for item in policy['original_controllers']:
            if terminal(item['owner_path'],module) is not None:continue
            handle = stack.enter_context(kernel.ReadOnlyProcess(item['pid']))
            sample = handle.sample()
            assert sample['creation_filetime'] == item['creation_filetime']
            samples.append(sample);handles[item['owner_path']] = handle
        if preflight:
            return dict(original_live_kernel_samples=samples,wait_completed=False)
        while True:
            assert time.monotonic()-start < policy['maximum_wait_seconds'],'closed_original_store5_wait_expired_no_native_retry'
            pending = [item for item in policy['original_controllers'] if terminal(item['owner_path'],module) is None]
            if not pending:break
            if time.monotonic()-last_progress >= 10:
                progress(dict(phase='waiting_for_original417_and418_terminal_records',
                    pending=[item['role'] for item in pending],elapsed_seconds=time.monotonic()-start,
                    processes_observed_read_only=True,models_executed=False))
                last_progress = time.monotonic()
            item = pending[0]
            assert item['owner_path'] in handles,'original_controller_missing_without_terminal_record'
            if handles[item['owner_path']].wait(2000):
                assert terminal(item['owner_path'],module) is not None,'original_controller_closed_without_valid_terminal_record'
        return dict(original_live_kernel_samples=samples,wait_completed=True,
                    elapsed_seconds=time.monotonic()-start)


def observer_binding(policy,module):
    owner_ref = ref(policy['observer_owner_path']);owner = module.bound(owner_ref,1024**2)
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['owned_job']['process_times']['creation_filetime'] == '134412592534797738'
    proof_ref = owner['verification']
    assert module.private(proof_ref['path']) == module.private(policy['observer_proof_path'])
    proof = module.bound(proof_ref,1024**2)
    assert proof['complete'] and proof['finished'] and proof['actual_native_identity_observed'] and proof['witness_created']
    assert proof['producer_root'] == policy['observer_source_root']
    assert proof['actual_self_kernel_sample_verified'] and proof['reused_observer_flow_functions'] == 5
    assert proof['old_source_suites_repeated'] is False and proof['models_executed'] is False
    witness_ref = proof['witness']
    assert module.private(witness_ref['path']) == module.private(policy['witness_path'])
    witness = module.bound(witness_ref,1024**2)
    assert witness['observer_source_record'] == policy['observer_entry']
    assert proof['native_identity'] == {key:witness[key] for key in ('pid','creation_filetime','executable')}
    return dict(complete=True,owner=owner_ref,proof=proof_ref,witness=witness_ref,
                original_observer_source_bound=True,original_observer_naturally_closed=True)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,native_repeated=False,
                 preflight_only=PREFLIGHT,independent_reading_complete=False,full_P8_accepted=False)
    try:
        before = source_closure(SDK)
        own,policy,native,module,kernel = declaration()
        waiting = wait_originals(policy,module,kernel,preflight=PREFLIGHT)
        state.update(waiting,producer_root=own['root_commit'],original_controls_not_modified=True,
                     old_source_suites_repeated=False,qualified_reader_modules_unchanged=True)
        if PREFLIGHT:
            assert source_closure(SDK) == before
            state.update(complete=True,base_sdk_unchanged=True,source_runtime_preflight_complete=True)
        else:
            observed = observer_binding(policy,module)
            native_owner_ref = ref(policy['native_owner_path'])
            native_owner = module.bound(native_owner_ref,1024**2)
            seal = module.bound(native_owner['seal_verification'],1024**2)
            recipe = dict(kind='axone_original_closed_store5_reading_recipe',schema_version=1,
                producer_root=own['root_commit'],reader_policy=ref(OWN/'protocol.json'),native_policy=ref(OWN/'native417-protocol.json'),
                native_owner=native_owner_ref,native_pointer=seal['pointer'],permanent_claim=policy['permanent_claim_path'],
                observer_binding=observed,qualified_reader_owner=policy['reader_qualification_owner'],
                qualified_reader_proof=policy['reader_qualification_proof'],source_root=str(SDK),
                models_executed_by_reader=False,full_P8_accepted=False)
            save(OUT/'input-recipe.json',recipe)
            sealer = load('store5_closed423_archive_root',OWN/'archive_sealer.py')
            result = module.read_closed_bundle(D,native,owner_ref=native_owner_ref,pointer_ref=seal['pointer'],
                permanent_claim=policy['permanent_claim_path'],witness_ref=observed['witness'],source_root=SDK,
                git_blob=lambda repo,commit,path:git(GIT,CACHE/repo,'show',commit+':'+path),
                gitlink=lambda commit,path:git(GIT,CACHE,'rev-parse',commit+':'+path).decode().strip(),
                verify_runtime=verify_runtime,source_closure=source_closure,root_identity=sealer.root_identity)
            assert source_closure(SDK) == before
            save(OUT/'independent-reading.json',result)
            state.update(complete=result['complete'],independent_reading_complete=result['independent_reading_complete'],
                engineering_gate_accepted=result['engineering_gate_accepted'],original_native_checks_passed=result['original_native_checks_passed'],
                original_models_executed=result['original_models_executed'],base_sdk_unchanged=True,
                recipe=ref(OUT/'input-recipe.json'),reading=ref(OUT/'independent-reading.json'),observer_binding=observed)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] in (['--worker'],['--worker','--preflight']):return worker()
    assert sys.argv[1:] in ([],['--preflight'])
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,native_repeated=False,preflight_only=PREFLIGHT,full_P8_accepted=False)
    try:
        limits = read(OWN/'protocol.json')['preflight_limits' if PREFLIGHT else 'reader_limits']
        args = ['--worker','--preflight'] if PREFLIGHT else ['--worker']
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=args,output=C/(TAG+'-job-01'),**limits) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = ref(OUT/'verification.json')
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
