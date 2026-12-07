"""Prepared native-only Windows gate; no build and no automatic resource retry."""
from pathlib import Path
import sys, os, json, hashlib, ctypes as C, traceback, re
from ctypes import wintypes as W
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding='utf-8')
assert sys.argv[1:] == ['--execute-reviewed-native18'], 'explicit_reviewed_invocation_required'
BASE = Path('C:/Projects/TimeLearnerWorker')
PLAN = BASE/'windows-domain-fixture-native-a6-plan.json'
plan = json.loads(PLAN.read_text(encoding='utf-8-sig'))
SOURCE = Path(plan['source_root']); RUNTIME = Path(plan['runtime_root'])
OUT = BASE/'jobs/windows-domain-fixture-native-a6'
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(SOURCE))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, runtime_content_identity, digest_json
from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate
OUT.mkdir(exist_ok=False)
def write(name, value):
    path = OUT/name; assert not path.exists(), str(path)
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')
def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''): h.update(block)
    return h.hexdigest()
def inventory(folder):
    return {p.relative_to(folder).as_posix(): {'bytes': p.stat().st_size, 'sha256': sha(p)}
            for p in sorted(folder.rglob('*')) if p.is_file()}
api = _Windows(); kernel = C.WinDLL('kernel32', use_last_error=True)
openjob = kernel.OpenJobObjectW; openjob.argtypes = (W.DWORD, W.BOOL, W.LPCWSTR); openjob.restype = W.HANDLE
def closed(name):
    C.set_last_error(0); handle = openjob(4, False, name)
    if handle:
        try: assert api.pids(handle) == []
        finally: api.close(handle)
        return 'empty'
    assert C.get_last_error() == 2
    return 'absent'
passed = False; before = {}; gates = []; closure = None
(OUT/'producer.py').write_bytes(Path(__file__).read_bytes())
write('prepared-plan.json', plan)
write('scope.json', {'native_only': True, 'explicit_reviewed_invocation': True, 'rebuild': False,
      'root': plan['root'], 'pulse': plan['pulse'], 'fcc_reader_root_matched': False,
      'scientific_worker_admitted': False, 'whole_plan_complete': False})
try:
    assert plan['root'] == '818dd80aa9c0a311ab3fae314449600f7edbc29f'
    assert plan['pulse'] == '3accbed3c5d6ac2eaff98970227485a9d899835c'
    assert plan['process_limits'] == {'memory_bytes': 3*1024**3, 'maximum_processes': 1,
                                     'backend_extra_available_physical_reserve_bytes': 256*1024**2}
    for path in (SOURCE, RUNTIME): assert path.resolve().is_relative_to(BASE.resolve()) and path.is_dir()
    a5 = BASE/'jobs/windows-domain-fixture-noop-a5'
    assert json.loads((a5/'terminal.json').read_text())['passed'] is True
    old = json.loads((a5/'build-result.json').read_text())
    assert old['execution'] == 'completed' and old['all_processes_closed'] is True and old['descendants_at_main_exit'] == []
    write('accepted-build-job-closure.json', {'job_name': old['job_name'], 'kernel_state': closed(old['job_name'])})
    closure = source_closure(SOURCE)
    assert closure == json.loads((a5/'source-after.json').read_text())
    assert closure['root'] == {'head': plan['root'], 'status': ''}
    assert closure['Libraries/Nmsdk-PulseLib']['head'] == plan['pulse']
    for name, record in closure.items():
        assert record['status'] == ''
        if name != 'root': assert record['head'] == record['recorded_gitlink']
    write('source-before.json', closure)
    text = (SOURCE/'Tests/Integration/Libraries/Test_PulseLib_NativeExecution.cpp').read_text(encoding='utf-8-sig')
    tests = {a+'/'+n for a, n in re.findall(r'^TEST\(\s*(\w+)\s*,\s*(\w+)\s*\)', text, re.M)}
    ids = [i for group in plan['groups'] for i in group['expected_test_ids']]
    assert len(plan['groups']) == 9 and len(ids) == len(set(ids)) == 18 and set(ids) <= tests
    for name, record in plan['expected_runtime_executables'].items():
        path = RUNTIME/name
        assert path.stat().st_size == record['bytes'] and sha(path) == record['sha256']
    for name in ('runtime-a6', 'runtime-windows-assigned-sdk-a1', RUNTIME.name):
        before[name] = inventory(BASE/name); write(name+'-before.json', before[name])
        assert before[name] == json.loads((a5/(name+'-after.json')).read_text())
    memory = api.Memory(); memory.length = C.sizeof(memory); api.check(api.memory_status(C.byref(memory)))
    write('resource-preflight.json', {'total_physical_bytes': int(memory.total_physical),
        'available_physical_bytes': int(memory.available_physical),
        'minimum_available_physical_bytes': plan['minimum_available_physical_bytes']})
    assert memory.available_physical >= 3*1024**3+256*1024**2, 'insufficient_memory_before_native18_no_retry'
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    os.environ['TIMELEARNER_OBSERVATION_TEST_DIR'] = str(OUT/'observation-fixture')
    os.environ['TIMELEARNER_PROFILE_TEST_DIR'] = str(OUT/'profile-fixture')
    backend = file_record(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')
    build_manifest = json.loads((a5/'build-runtime.json').read_text())
    for group in plan['groups']:
        label = group['label']
        manifest = {'schema_version': 2, 'windows_source_root': str(SOURCE), 'source_closure': closure,
            'executable': file_record(RUNTIME/'Test_PulseLib_StorageComponents.exe'),
            'app_ini': file_record(RUNTIME/'NeuroModelerConsole.ini'), 'compiler': build_manifest['compiler'],
            'resolved_libraries': [file_record(p) for p in sorted(RUNTIME.glob('*.dll'))],
            'loaded_process_files': None, 'windows_backend': backend,
            'build_flags': {'role': 'windows_domain_capture_diagnostic', 'windows_backend_sha256': backend['sha256'],
                            'parallelism': 1, 'ASan': False, 'rebuild': False},
            'loader_environment': {k: os.environ.get(k) for k in ('PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM')}}
        manifest['runtime_identity'] = runtime_content_identity(manifest)
        manifest['runtime_fingerprint'] = digest_json(manifest['runtime_identity'])
        write(label+'-runtime.json', manifest)
        spec = {'kind': 'timelearner_native_test_gate', 'schema_version': 4,
            'runtime_manifest': str(OUT/(label+'-runtime.json')), 'source_root': str(SOURCE),
            'expected_test_ids': group['expected_test_ids'], 'maximum_wall_seconds': group['maximum_wall_seconds'],
            'asan_options': '', 'cooperative_runtime_capture': True,
            'process_limits': {'memory_bytes': 3*1024**3, 'maximum_processes': 1}, 'worker_lock': plan['worker_lock']}
        write(label+'-spec.json', spec)
        gate = run_native_gate(OUT/(label+'-spec.json'), OUT/label)
        gates.append(gate); write(label+'-result.json', gate)
        assert gate['execution'] == 'completed' and gate['validity'] == 'valid' and gate['assertion_status'] == 'passed', gate
        assert gate['inventory']['observed'] == len(group['expected_test_ids'])
        assert inventory(RUNTIME) == before[RUNTIME.name] and source_closure(SOURCE) == closure
    assert sum(g['inventory']['observed'] for g in gates) == 18
    passed = True
except BaseException as error:
    write('exception.json', {'reason': str(error), 'traceback': traceback.format_exc()})
finally:
    unchanged = {}
    for name, records in before.items():
        after = inventory(BASE/name); write(name+'-after.json', after); unchanged[name] = after == records
    source_after = source_closure(SOURCE); write('source-after.json', source_after)
    passed = passed and all(unchanged.values()) and source_after == closure
    write('terminal.json', {'passed': passed, 'groups_finished': len(gates), 'expected_cases': 18,
        'runtime_inventories_unchanged': unchanged, 'scientific_worker_admitted': False,
        'training_certificate_eligible': False, 'classification_evaluated': False, 'whole_plan_complete': False})
    print('FINISHED', passed, flush=True)
raise SystemExit(0 if passed else 1)
