"""Wait for the closed P8 export, then seal, settle and independently read it on .15."""
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
QUALIFY = Path(__file__).name == 'qualify-readiness21-reader-369.py'
TAG = 'readiness21-lifecycle369-qualification' if QUALIFY else 'readiness21-lifecycle369'
OWN = C/(TAG+'-source-01')
OWNER = C/(TAG+'-owner-01')
OUT = D/'Reviews'/(TAG+'-01')
META = C/(TAG+'-git-01')
NATIVE = D/'NativeChecks/readiness21-686-n14-01'
COPY = D/'Reviews/readiness21-export368-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''), GIT_NO_LAZY_FETCH='1')
sys.path[:0] = [str(OWN), str(SDK)]
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import source_closure, runtime_content_identity, digest_json


def read(path, maximum=64*1024**2):
    path = Path(path);assert 0 < path.stat().st_size <= maximum
    return json.loads(path.read_bytes())


def record(path):
    path = Path(path);before = path.stat()
    with path.open('rb') as stream:
        value = dict(bytes=before.st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())
    after = path.stat();assert (before.st_size,before.st_mtime_ns,before.st_ino) == (after.st_size,after.st_mtime_ns,after.st_ino)
    return value


def save(path, value, *, mutable=False):
    raw = (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode();assert len(raw) <= 64*1024**2
    with Path(path).open('wb' if mutable else 'xb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())


def load(name, path):
    spec = importlib.util.spec_from_file_location(name,path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def natural(job):
    return (job['execution'] == 'completed' and job['returncode'] == 0 and job['validity'] == 'valid' and
            job['all_processes_closed'] and not job['descendants_terminated'])


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    assert not META.exists()
    done = subprocess.run([str(GIT),'init','--bare','--initial-branch=axone_metadata',str(META)],capture_output=True,creationflags=0x08000000)
    assert done.returncode == 0
    pack = OWN/own['pack']['name'];assert record(pack) == {key:own['pack'][key] for key in ('bytes','sha256')}
    with pack.open('rb') as stream:
        done = subprocess.run([str(GIT),'-C',str(META),'index-pack','--stdin'],stdin=stream,capture_output=True,creationflags=0x08000000)
    assert done.returncode == 0
    (META/'shallow').write_text(own['root_commit']+'\n',encoding='ascii')
    def blob(commit,path):
        return subprocess.check_output([str(GIT),'-C',str(META),'show',commit+':'+path],creationflags=0x08000000)
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {key:row[key] for key in ('bytes','sha256')}
        assert path.read_bytes() == blob(own['root_commit'],row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes())
    raw = (OWN/'reading-policy.json').read_bytes();assert record(OWN/'reading-policy.json') == own['policy_record']
    assert raw == blob(own['bin_commit'],own['policy_workspace_path'])
    assert subprocess.check_output([str(GIT),'-C',str(META),'rev-parse',own['root_commit']+':Bin'],
                                  creationflags=0x08000000).decode().strip() == own['bin_commit']
    policy = json.loads(raw)
    assert policy['kind'] == 'axone_readiness21_closed_lifecycle_protocol' and policy['schema_version'] == 1
    assert policy['compiled_root'] == '686dbaf1267f2844f9eab939038617f0e9f7ae5c'
    assert policy['copy_producer_root'] == 'b644381e8b378da696aa8b0ee90ac8a03560487a'
    assert policy['limits'] == dict(memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=90000)
    assert policy['maximum_primary_bytes'] == 8*1024**3 and policy['maximum_files'] == 1000000
    assert policy['models_executed'] is False and policy['native_repeated'] is False and policy['full_P8_accepted'] is False
    contract = load('readiness21_reader_contract369',OWN/'portable_readiness21_native.py')
    assert contract.INDEX == policy['bundle_index_record'] and contract.RECIPE == policy['original_recipe_record']
    assert record(NATIVE/'first-native-claim.json') == policy['first_claim_record']
    claim = read(NATIVE/'first-native-claim.json');contract.claim(claim)
    assert claim['producer_root_commit'] == policy['native_producer_root']
    start = read(NATIVE/'first-native-start.json');assert start['first_claim_record'] == policy['first_claim_record']
    assert start['automatic_native_retry_allowed'] is False and start['producer_root_commit'] == policy['native_producer_root']
    return own, policy, contract, claim


def wait_publication(policy):
    started = time.monotonic()
    while not (COPY/'publication.json').exists():
        assert time.monotonic()-started < 88000, 'copy_publication_wait_expired_no_native_retry'
        save(OUT/'wait.json',dict(phase='waiting_for_original_readiness21_closed_export',
            publication=str(COPY/'publication.json'),monotonic_wait_seconds=time.monotonic()-started,
            native_repeated=False,models_stopped=False),mutable=True)
        time.sleep(15)
    publication = read(COPY/'publication.json')
    assert publication['complete'] and publication['producer_root'] == policy['copy_producer_root']
    assert publication['native_repeated'] is False and set(publication['files']) == {'copy-owner.json','copy-verification.json','canonical-files.json'}
    for name,value in publication['files'].items():assert record(COPY/name) == value
    owner = read(COPY/'copy-owner.json');proof = read(COPY/'copy-verification.json')
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert {key:owner['verification'][key] for key in ('bytes','sha256')} == record(COPY/'copy-verification.json')
    assert proof['finished'] and proof['complete'] and proof['producer_root'] == policy['copy_producer_root']
    assert proof['all_files_sha_verified'] and proof['native_repeated'] is False and proof['models_executed'] is False
    assert proof['canonical_inventory_record'] == record(COPY/'canonical-files.json')
    return proof, read(COPY/'canonical-files.json')


def settle_existing(claim, pointer):
    ticket = claim['capacity_admission']['ticket']
    assert ticket['reserved_bytes'] == 8*1024**3 and ticket['attempt_id'] == NATIVE.name
    ticket_path = D/'Reservations/MainDisk'/(NATIVE.name+'.json')
    assert read(ticket_path) == ticket and record(ticket_path) == claim['capacity_admission']['ticket_record']
    pool = DiskCapacity(ticket['registry_directory'])
    with pool.transaction() as db:
        row = db.execute('SELECT * FROM allocations WHERE token=?',(ticket['token'],)).fetchone()
        assert row is not None and json.loads(row['ticket_record']) == record(ticket_path)
        current = row['state']
        if current == 'committed':
            assert row['actual'] == pointer['total_bytes'] and json.loads(row['closure_record']) == pointer
            q = pool.quantities(db)
            return dict(**q,exceeded_reservation=row['actual']>row['requested'],
                        over_capacity=q['reserved_bytes']+q['committed_bytes']>q['capacity_bytes'],existing_identical_settlement_reused=True)
        assert current == 'reserved'
    result = pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
    result['existing_identical_settlement_reused'] = False
    return result


def independent(policy, contract, document):
    helper = load('readiness21_closed_reading369',OWN/'readiness21_closed_reading.py')
    runtime = read(NATIVE/'runtime.json');template = read(NATIVE/'node-inputs/runtime-template.json')
    assert read(NATIVE/'native-gate/runtime.json') == runtime
    assert record(NATIVE/'node-inputs/diagnostic-contract.json') == contract.RECIPE
    assert contract.recipe(read(NATIVE/'node-inputs/diagnostic-contract.json')) == list(contract.TESTS)
    original = read(NATIVE/'node-owner/source/source.json')
    assert original['root_commit'] == policy['native_producer_root']
    assert record(NATIVE/'node-owner/source/run-node-readiness21-364.py') == original['entry_record']
    assert original['entry_record']['sha256'] == policy['native_controller_sha256']
    assert record(NATIVE/'node-owner/source/launch-policy.json') == original['policy_record']
    assert original['policy_record']['sha256'] == policy['native_launch_policy_sha256']
    original_owner = read(NATIVE/'node-owner/result.json')
    assert original_owner['finished'] and original_owner['owned_job']['all_processes_closed']
    assert original_owner['owned_job']['process_times']['creation_filetime'] == policy['worker_creation_filetime']
    assert original_owner['native_result_record'] == record(NATIVE/'result.json')
    rb = helper.runtime_binding(runtime,template,policy,runtime_content_identity,digest_json)
    process = read(NATIVE/'native-gate/process/result.json');identity = read(NATIVE/'native-gate/process/owned-process.json')
    specification = read(NATIVE/'native-gate/specification.json')
    assert read(NATIVE/'gate-specification.json') == specification
    pb = helper.process_binding(process,identity,read(NATIVE/'native-gate/process/request.json'),specification,runtime,policy,contract.TESTS)
    for name in ('limits-before-exec.json','limits-after.json'):
        limits = read(NATIVE/'native-gate/process'/name)
        assert {key:limits[key] for key in ('flags','memory_bytes','maximum_processes')} == dict(
            flags=0x2000|0x200|0x8,memory_bytes=8*1024**3,maximum_processes=8)
    try:
        capture = helper.capture_binding(process,identity,
            read(NATIVE/'native-gate/process/capture-ready.json'),read(NATIVE/'native-gate/process/capture-ack.json'),
            read(NATIVE/'native-gate/process/boundary-loaded-files.json'),read(NATIVE/'native-gate/process/loaded-files.json'),runtime)
    except (OSError,ValueError,TypeError,KeyError) as error:
        capture = dict(complete=False,error=str(error),unknown_not_replaced_by_success=True)
    junit = helper.junit_reading(NATIVE/'native-gate/native.xml',contract.TESTS,audit_junit)
    outcome = helper.engineering_acceptance(document,process,capture,junit)
    return dict(**outcome,runtime_binding=rb,process_binding=pb,capture=capture,junit=junit,
                original_node_owner=original_owner,original_process=process,original_negative_outcomes_preserved=True)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(kind='axone_readiness21_closed_lifecycle_qualification' if QUALIFY else 'axone_readiness21_closed_lifecycle',
                 complete=False,models_executed=False,native_repeated=False,full_P8_accepted=False)
    try:
        own,policy,contract,claim = declaration();before = source_closure(SDK)
        if QUALIFY:
            tests = load('readiness21_closed_reading_tests369',OWN/'test_readiness21_closed_reading.py')
            result = unittest.TextTestRunner(stream=sys.stderr,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
            units = dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped))
            assert units == dict(tests_run=16,failures=0,errors=0,skipped=0)
            state.update(source_tests=units,existing_real_first_claim_verified=True,capacity_registry_changed=False)
        else:
            accepted = read(C/'readiness21-lifecycle369-qualification-owner-01/result.json')
            qualification = read(D/'Reviews/readiness21-lifecycle369-qualification-01/verification.json')
            assert accepted['complete'] and natural(accepted['owned_job']) and qualification['complete']
            assert qualification['producer_root'] == own['root_commit'] and qualification['source_tests']['tests_run'] == 16
            copied,expected = wait_publication(policy)
            seal = load('readiness21_closed_sealer369',OWN/'Seal-Server15Attempt.py')
            actual,total = seal.inventory(NATIVE,policy['maximum_primary_bytes'],policy['maximum_files'])
            assert actual == expected and total == copied['canonical_bytes']
            document = read(NATIVE/'result.json');contract.terminal(document)
            assert record(NATIVE/'first-native-claim.json') == policy['first_claim_record']
            pointer_path = D/'Seals'/NATIVE.name/'pointer.archive.json'
            common = dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                          maximum_bytes=policy['maximum_primary_bytes'],maximum_files=policy['maximum_files'])
            with redirect_stdout(io.StringIO()):
                if not pointer_path.exists():
                    seal.seal(SimpleNamespace(**common,attempt=NATIVE,role='native',seal_id=NATIVE.name))
                seal.verify(SimpleNamespace(**common,verify_pointer=pointer_path))
            pointer = read(pointer_path);assert pointer['file_count'] == len(expected) and pointer['total_bytes'] == total
            settlement = settle_existing(claim,pointer)
            assert not settlement['exceeded_reservation'] and not settlement['over_capacity']
            save(OUT/'seal-and-settlement.json',dict(complete=True,archive_pointer_record=record(pointer_path),capacity_settlement=settlement,
                original_native_checks_passed=document['native_checks_passed'],existing_ticket_reused=True))
            reading = independent(policy,contract,document);save(OUT/'independent-engineering-reading.json',reading)
            assert seal.inventory(NATIVE,policy['maximum_primary_bytes'],policy['maximum_files']) == (expected,total)
            state.update(independent_reading_complete=True,engineering_gate_accepted=reading['engineering_gate_accepted'],
                junit_complete=reading['junit']['complete'],capture_complete=reading['capture']['complete'],
                original_native_checks_passed=document['native_checks_passed'],canonical_files=len(expected),canonical_bytes=total,
                archive_pointer_record=record(pointer_path),capacity_settlement=settlement)
        assert source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],compiled_sdk_unchanged=True)
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:];own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_readiness21_closed_lifecycle_owner',complete=False,models_executed=False,native_repeated=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/(TAG+'-job-01'),
                         memory_bytes=1024**3,maximum_processes=8,maximum_wall_seconds=600 if QUALIFY else 90000) as owned:
            job = owned.wait()
        state['owned_job'] = job;state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
