"""Bind qualified P7 components to actual scientific actors.

Source probes cannot execute models. Real actors additionally require a
published runtime authority and retain every original scientific admission.
"""
from contextlib import contextmanager
from copy import deepcopy
import ctypes
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from types import SimpleNamespace

C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-scientific-operations475-source-01'
CONTROL = C/'p7-complete-control466-source-01'
AUTHORITY = C/'p7-scientific-runtime-authority-v2.json'
AUTHORITY_REFERENCE = C/'p7-scientific-runtime-authority-v2.publication.json'
ROOT = '4683d09e347a2fcbfe3e8cdf60458204e24365ba'
GIB = 1024**3
MIB = 1024**2
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
ACTORS = {role:role.replace('_', '-')+'-p7-scientific475.py' for role in ('group', 'matrix', 'gate', 'case_reader')}
DEPENDENCIES = {
    'prior473': ('p7-scientific-operations473-source-01', 'p7-scientific-operations473-01', 'p7-scientific-operations473-job-01',
                 'f15dd6348f69cc687134d0eab66bafe1ff033cb4', '666009e435ff7c70dfd7a8b330c501a92030bf17', 10, (3*GIB, 16, 3600)),
    'scope': ('p7-scientific472-source-01', 'p7-scientific472-source-01', 'p7-scientific472-job-01',
              '3d3dffa2bdca8a67c067006ae9157b6684185054', '196a4242e530e4786acf8b878d86c01430bad0f3', 10, (3*GIB, 4, 1800)),
    'entries': ('p7-scientific-entries469-source-01', 'p7-scientific-entries469-01', 'p7-scientific-entries469-job-01',
                '3dc45af4c84fa9fcad934cfc5d8a7a3efb4857be', '563429483c52e5bb57e3b75f1b0c0d63b6d8f53e', 10, (2*GIB, 4, 1800)),
    'loader': ('p7-captured-loader470-source-01', 'p7-captured-loader470-01', 'p7-captured-loader470-job-01',
               'b582333fa26340e7c8874bab09219ab16247b122', '04f263172cbb8650cee0071d6b6593c41b04bf57', 6, (3*GIB, 16, 7200)),
}
_CONTROL = None
_CTX = None


def need(condition, reason):
    if not condition:raise ValueError('P7_scientific_operations_'+reason)


def record(path, bound=MIB):
    path = Path(path);before = path.stat()
    need(path.is_file() and not path.is_symlink() and not path.is_junction() and 0 <= before.st_size <= bound,
         'bounded_regular_file')
    raw = path.read_bytes();after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns),
         'changed_during_read')
    return dict(path=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path, bound=MIB):record(path, bound);return json.loads(Path(path).read_bytes())


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
    need(len(raw) <= MIB, 'metadata_output_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo, commit, name):
    result = subprocess.run([str(GIT), '-C', str(repo), 'show', commit+':'+name],
                            capture_output=True, timeout=60, creationflags=0x08000000)
    need(result.returncode == 0 and 0 < len(result.stdout) <= MIB, 'published_source')
    return result.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path);module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module;spec.loader.exec_module(module);return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def control():
    global _CONTROL
    if _CONTROL is None:
        path = CONTROL/'p7_complete_control_operations.py'
        need(path.read_bytes() == blob(CACHE, 'fdb47a02526909f762c4a86fcbc6b5cda14856cb',
             'Scripts/StructTrain/AxoneTimeLearner/'+path.name), 'qualified_control_operations')
        sys.path[:0] = [str(CONTROL), str(VIEW), str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
        _CONTROL = load('P7_scientific475_control_operations', path)
        _CONTROL.legacy().operations().configure_environment()
    return _CONTROL


def package(directory, expected_root, expected_bin):
    source = read(directory/'source.json');refs = {str(directory/'source.json'):record(directory/'source.json')}
    need(source['root_commit'] == expected_root and source['bin_commit'] == expected_bin and
         1 <= len(source['files']) <= 16, 'source_package_origin')
    pair = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', expected_root+':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(pair.returncode == 0 and pair.stdout.decode().strip() == expected_bin, 'source_package_gitlink')
    for row in source['files']:
        path = directory/row['name'];ref = record(path)
        need(all(ref[k] == row[k] for k in ('bytes', 'sha256')) and
             path.read_bytes() == blob(CACHE, expected_root, row['workspace_path']), 'actual_source_package_bytes')
        refs[str(path)] = ref
    policy_path = directory/'protocol.json'
    need(policy_path.read_bytes() == blob(CACHE/'Bin', expected_bin, source['policy_workspace_path']), 'published_package_policy')
    refs[str(policy_path)] = record(policy_path)
    return source, read(policy_path), refs


def accepted(role):
    directory, output, job, root, bin_commit, count, limits = DEPENDENCIES[role]
    directory, output, job = C/directory, D/'Reviews'/output, C/job
    source, policy, refs = package(directory, root, bin_commit)
    proof, owner = read(output/'verification.json'), read(output/'owner.json')
    identity, request, closed = [read(job/name) for name in ('owned-process.json', 'request.json', 'result.json')]
    entry = Path(source['entry_record']['path']);actual = record(entry)
    need(natural(owner) and owner == closed and identity['job_name'] == request['job_name'] == owner['job_name'] and
         identity['creation_filetime'] == owner['process_times']['creation_filetime'] and
         int(owner['process_times']['exit_filetime']) > int(identity['creation_filetime']) and
         request['entry'] == dict(path=str(entry), size=actual['bytes'], sha256=actual['sha256']) and
         request['working_directory'] == str(job) and request['arguments'] == ['--worker'] and
         (request['memory_bytes'], request['maximum_processes'], request['maximum_wall_seconds']) == limits and
         entry.read_bytes() == (directory/entry.name).read_bytes(), 'naturally_closed_actual_dependency_'+role)
    need(proof['complete'] is True and proof['finished'] is True and
         proof['producer_root'] == root and proof['producer_bin'] == bin_commit and
         proof['source_tests'] == dict(tests_run=count, failures=0, errors=0, skipped=0) and
         proof['models_executed'] is False and proof['compiler_executed'] is False and
         proof['scientific_P7_admitted'] is False, 'qualified_dependency_scope_'+role)
    for path in (output/'verification.json', output/'owner.json', entry,
                 job/'owned-process.json', job/'request.json', job/'result.json'):
        refs[str(path)] = record(path)
    return directory, proof, refs


def declaration():
    source = read(OWN/'source.json')
    expected = {'p7_scientific_operations.py', 'test_p7_scientific_operations.py',
                'qualify-scientific-operations475.py', *ACTORS.values()}
    need(source['kind'] == 'axone_P7_scientific_operations_source' and
         len(source['files']) == len(expected) and {r['name'] for r in source['files']} == expected,
         'exact_operational_source_roster')
    source, policy, refs = package(OWN, source['root_commit'], source['bin_commit'])
    need(Path(__file__).resolve() == OWN/'p7_scientific_operations.py' and
         policy['kind'] == 'axone_P7_scientific_operations_protocol' and policy['schema_version'] == 1 and
         policy['new_source_tests'] == 4 and policy['retained473_source_tests'] == 10 and policy['execution_root'] == ROOT and
         policy['cases'] == 16740 and policy['groups'] == 1674 and policy['parents'] == 310 and
         policy['runtime_execution_allowed'] is False and policy['models_allowed'] is False and
         policy['compiler_allowed'] is False and policy['scientific_P7_admitted'] is False and
         policy['automatic_native_retry_allowed'] is False and
         all(policy[k] is True for k in ('closed_scope472_required', 'closed_entries469_required',
             'closed_loader470_required', 'exact_static_inputs_and_all_eight_dynamic_roles_required',
             'actual_parent_job_membership_required', 'separate_published_runtime_authority_required')) and
         policy['limits'] == dict(memory_bytes=3*GIB, maximum_processes=16, maximum_wall_seconds=3600) and
         policy['source_role_probe'] == dict(memory_bytes=GIB, maximum_processes=8, maximum_wall_seconds=300) and
         policy['parent_kernel_probe'] == dict(memory_bytes=2*GIB, maximum_processes=16,
             maximum_wall_seconds=86700, short_source_probe_only=True),
         'published_source_only_policy')
    return source, policy, refs


def source_binding():
    """No environment mutation after the initial control() configuration."""
    global _CTX
    if _CTX is not None:return _CTX
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
    ctrl = control();p, control_binding = ctrl.source_binding();source, policy, refs = declaration()
    qualified = {}
    for role in DEPENDENCIES:
        directory, proof, more = accepted(role);qualified[role] = (directory, proof);refs.update(more)
    scope_dir, scope_proof = qualified['scope'];entry_dir, unused = qualified['entries'];loader_dir, loader_proof = qualified['loader']
    need(loader_proof['full_original_postflight_statements_executed'] is True and
         loader_proof['original_negative_promoted'] is False and
         loader_proof['actual_control_models_replayed'] is False, 'closed_captured_loader_readback')
    loader_helper = load('P7_scientific475_loader_evidence', loader_dir/'read-captured-loader470.py')
    loader_helper.closed_evidence()
    audit_helper = load('P7_scientific475_audit_evidence', scope_dir/'qualify-scientific-inputs472.py')
    audit, counts, more = audit_helper.actual_audit();refs.update(more)
    routing = load('P7_scientific475_exact_scope', scope_dir/'p7_scientific_input_scope.py')
    entries = load('P7_scientific475_exact_entries', entry_dir/'p7_scientific_actor_entries.py')
    import robustness_group_plan as group_plan
    index_path = VIEW/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/window-group-plan-v1/index.json'
    def source_bytes(name):return (VIEW/name).read_bytes()
    scope = routing.ScientificScope(read(index_path), source_bytes, ROOT, str(D), group_plan.pending)
    parent_counts = scope.validate_counts(audit, counts)
    need(scope.summary() == scope_proof['scope'], 'same_qualified_all16740_scope')
    control_capacity, unused = ctrl.legacy().capacity_binding(p)
    capacity = load('P7_scientific475_capacity128', scope_dir/'p7_scientific_input_capacity.py')
    import p7_input_execution_adapter as adapter
    plan = read(D/'Reviews/p7-complete-control466-control-01/verification.json')['plan']
    actual_loader = None
    for suffix in ('s0', *('p'+str(i) for i in range(10))):
        path = D/'NativeChecks'/(plan['control_family']+'-'+suffix+'-01')/'runtime.json'
        manifest = read(path);environment = manifest['loader_environment']
        need(set(environment) == {'PATH', 'QT_PLUGIN_PATH', 'QT_QPA_PLATFORM'} and
             type(environment['PATH']) is str and environment['PATH'] and '\0' not in environment['PATH'] and
             environment['QT_PLUGIN_PATH'] is None and environment['QT_QPA_PLATFORM'] is None and
             (actual_loader is None or actual_loader == environment), 'same_actual_closed_loader')
        actual_loader = deepcopy(environment);refs[str(path)] = record(path)
    entry_paths = {role:OWN/name for role, name in ACTORS.items()}
    binding = dict(kind='axone_P7_scientific_actual_operational_binding', schema_version=1,
        root_commit=source['root_commit'], bin_commit=source['bin_commit'], compiled_execution_root=ROOT,
        exact_scientific_scope=scope.summary(), actual_entries={k:record(v) for k,v in entry_paths.items()},
        control_source_binding=control_binding, qualified_evidence=deepcopy(refs),
        resource_profile=deepcopy(p.PROFILE), loader_environment=actual_loader,
        scientific_input_capacity=deepcopy(capacity.PROFILE), control_input_capacity=deepcopy(control_capacity.PROFILE),
        runtime_execution_authorized=False, separate_runtime_authority_required=True,
        scientific_matrix_complete=False, automatic_native_retry_allowed=False)
    _CTX = SimpleNamespace(ctrl=ctrl, p=p, source=source, policy=policy, binding=binding, refs=refs,
        routing=routing, entries=entries, scope=scope, counts=parent_counts, capacity=capacity, control_capacity=control_capacity, adapter=adapter,
        plan=plan, control_binding=control_binding, entry_paths=entry_paths,
        runtime_authorization=None,
        raw_bundle=(VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes())
    return _CTX


def unchanged(x):
    for path, ref in x.refs.items():need(record(path, 8*MIB) == ref, 'operational_evidence_changed')
    need(x.ctrl.source_binding()[1] == x.control_binding, 'closed_control_source_changed')


def apply_loader(x):
    for name, value in x.binding['loader_environment'].items():
        if value is None:os.environ.pop(name, None)
        else:os.environ[name] = value


def alias(name, module):
    sys.modules[name] = module
    sys.modules['Scripts.StructTrain.AxoneTimeLearner.'+name] = module
    package_module = importlib.import_module('Scripts.StructTrain.AxoneTimeLearner')
    setattr(package_module, name, module)


def actual_parent(x):
    """The supervisor is a real child inside the actual scientific slot Job."""
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api = _Windows();kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    folder = Path.cwd();identity, request = read(folder/'owned-process.json'), read(folder/'request.json')
    entry = record(x.entry_paths['group'])
    need(request['job_name'] == identity['job_name'] and
         request['entry'] == dict(path=entry['path'], size=entry['bytes'], sha256=entry['sha256']) and
         (request['memory_bytes'], request['maximum_processes'], request['maximum_wall_seconds']) == (2*GIB, 16, 86700),
         'actual_scientific_parent_slot')
    current = kernel.GetCurrentProcess;current.restype = api.W.HANDLE;current.argtypes = []
    open_job = kernel.OpenJobObjectW;open_job.restype = api.W.HANDLE
    open_job.argtypes = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR]
    handle = open_job(0x0004, False, identity['job_name']);api.check(handle)
    try:
        member = api.W.BOOL();api.check(api.in_job(current(), handle, ctypes.byref(member)))
        limits = api.limits(handle)
        need(bool(member.value) and limits['memory_bytes'] == 2*GIB and limits['maximum_processes'] == 16 and
             os.getpid() in api.pids(handle), 'actual_scientific_gate_kernel_membership')
        return dict(pid=os.getpid(), identity=api.identity(current()), slot_identity=identity,
                    slot_request_record=record(folder/'request.json'), slot_job_membership_observed=True,
                    loaded_native_files_captured_by_this_wrapper=False)
    finally:api.close(handle)


def expected_inputs(x, gate, case, *, after):
    cfg_path = VIEW/case['condition_record']['workspace_path'];ref = record(cfg_path)
    need(all(ref[k] == case['condition_record'][k] for k in ('bytes', 'sha256')), 'exact_case_source')
    cfg = read(cfg_path);parent = read(gate/'P7-parent-admission-before.json')
    need(cfg['id'] == case['case_id'] and cfg['model_id'] == case['model_id'] == parent['model_id'], 'same_actual_parent')
    if after:need(read(gate/'P7-parent-admission-after.json') == parent, 'unchanged_actual_parent_admission')
    import robustness_native_contract as native
    return native.merge_external_inputs(cfg['external_data_inputs'], parent['external_data_inputs'])


def receipt_fields_valid(x, value, case, declaration_scope, bundle):
    need(value['kind'] == 'axone_P7_scientific_actual_input_capacity' and value['schema_version'] == 1 and
         value['operational_binding'] == x.binding and value['scientific_case'] == case and
         x.runtime_authorization is not None and value['runtime_authority_evidence'] == x.runtime_authorization and
         value['actual_gate_entry'] == record(x.entry_paths['gate']) and
         value['unchanged_base_supervisor'] == record(VIEW/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py') and
         value['declaration_scope'] == declaration_scope and value['bundle'] == bundle and
         value['actual_parent_slot']['slot_job_membership_observed'] is True and
         value['models_executed_by_bundle_adapter'] is False and value['compiled_runtime_identity_modified'] is False,
         'exact_actual_scientific_input_receipt')


@contextmanager
def installed(x, *, parent=None):
    _, verify_control = x.ctrl.legacy().input_receipts(x.control_binding, x.control_capacity)
    def create(rows, destination, declaration, case):
        need(parent is not None and x.runtime_authorization is not None, 'actual_authorized_gate_parent_required')
        static = expected_inputs(x, destination.parent, case, after=False)
        bundle = x.capacity.module(x.raw_bundle)
        scoped = x.routing.validate_created_rows(x.capacity, bundle, rows, static, x.counts[case['model_id']]['static_members'])
        unchanged(x)
        save(destination.parent/'input-capacity-profile.json', dict(kind='axone_P7_scientific_actual_input_capacity',
            schema_version=1, operational_binding=x.binding, scientific_case=case,
            runtime_authority_evidence=x.runtime_authorization,
            actual_gate_entry=record(x.entry_paths['gate']),
            unchanged_base_supervisor=record(VIEW/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'),
            actual_parent_slot=parent, declaration_scope=scoped, bundle=declaration,
            models_executed_by_bundle_adapter=False, compiled_runtime_identity_modified=False))
    def verify(gate, case):
        bundle_path = gate/'external-inputs.bundle.json';packed = read(bundle_path, 64*MIB)
        rows = [member['declaration'] for member in packed['members']]
        static = expected_inputs(x, gate, case, after=True)
        bundle = x.capacity.module(x.raw_bundle)
        scoped = x.routing.validate_created_rows(x.capacity, bundle, rows, static, x.counts[case['model_id']]['static_members'])
        receipt_fields_valid(x, read(gate/'input-capacity-profile.json'), case, scoped,
                             dict(name='exact_input_bundle', **record(bundle_path, 64*MIB)))
    with x.routing.installed_bundle(x.scope, x.adapter, x.capacity, x.raw_bundle,
            control_capacity=x.control_capacity, control_scope=x.ctrl.legacy().exact_gate_scope(x.plan), verify_scientific=verify,
            verify_control=verify_control, create_scientific=create if parent is not None else None) as bundle:
        yield bundle


def require_profile(x, directory):
    value = read(directory/'scientific-operational-profile.json')
    need(x.runtime_authorization is not None and value == profile_value(x), 'sealed_actual_operational_profile')


def profile_value(x):
    return dict(kind='axone_P7_scientific_operational_profile', schema_version=1,
                operational_binding=x.binding, runtime_authority_evidence=x.runtime_authorization)


def modules(x):
    # Install the qualified names projection used lazily by the aggregate.
    controller = x.p.load_base('controller', 'run_robustness_control_controller')
    alias('run_robustness_control_controller', controller)
    ids = controller.names(ROOT, x.plan['controlled_condition_id'])
    need(ids['execution'] == x.plan['control_family']+'-execution-01', 'same_actual_complete_control_family')
    admission = x.ctrl.legacy().operations().resource_admission(x.p, x.control_binding)
    alias('robustness_group_admission', admission)
    def base(role, name, callback=None):
        return x.entries.load_base(role, name, source=VIEW, entries=x.entry_paths, case_reader_module=callback)
    archived = base('archived', 'robustness_archived_group');alias('robustness_archived_group', archived)
    original_stage = archived.native_stage
    def stage(*args, **kwargs):
        result = original_stage(*args, **kwargs)
        pointer, folder, report, manifest, directory, mapping, original = result
        require_profile(x, folder)
        capability = mapping[str(original/'capability.json')]
        x.p.check_group_capability(read(capability), manifest)
        return result
    archived.native_stage = stage
    group = base('group', 'run_robustness_native_group');alias('run_robustness_native_group', group)
    old_seal, old_stop = group.seal_attempt, group.stop_reason
    def seal(sealer, data, output, kind):
        need(Path(data) == D and Path(output).parent in (D/'NativeChecks', D/'Experiments'), 'own_scientific_output')
        name = Path(output).name
        need(name.startswith('p7g-'+ROOT[:8]+'-') or name.startswith('p7m-'+ROOT[:8]+'-'), 'own_scientific_namespace')
        unchanged(x);profile = Path(output)/'scientific-operational-profile.json'
        need(x.runtime_authorization is not None, 'authorized_runtime_profile_required')
        if profile.exists():need(read(profile) == profile_value(x), 'existing_operational_profile_changed')
        else:save(profile, profile_value(x))
        return old_seal(sealer, data, output, kind)
    def stop(*args, **kwargs):
        from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
        return old_stop(*args, **kwargs) or x.p.memory_stop_reason(memory()['available_physical_bytes'])
    group.seal_attempt, group.stop_reason = seal, stop
    original_run = group.run
    def run(arguments):
        # Wait before reserving quantities or acquiring permanent claims.
        # Never terminate another task to satisfy the declared host23 floor.
        from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
        deadline = time.monotonic()+172800
        while True:
            available = memory()['available_physical_bytes']
            active = group.compute.blockers(group.compute.process_inventory())
            if x.p.resources_available(available, active_compute=bool(active)):break
            need(time.monotonic() < deadline, 'host23_wait_expired_before_claims')
            time.sleep(2.)
        return original_run(arguments)
    group.run = run
    original_prepare = admission.prepare_tickets
    def prepare(*args, **kwargs):
        result = original_prepare(*args, **kwargs)
        from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
        need(x.p.resources_available(memory()['available_physical_bytes']), 'host23_before_worker_resume')
        return result
    admission.prepare_tickets = prepare
    readers = []
    def reader(source):
        need(Path(source) == VIEW, 'fresh_reader_source')
        result = base('case_reader', 'P7_scientific475_reader_'+str(len(readers)))
        readers.append(result);return result
    resume = base('resume', 'robustness_group_resume', reader);alias('robustness_group_resume', resume)
    matrix = base('matrix', 'run_robustness_group_matrix');alias('run_robustness_group_matrix', matrix)
    gate = base('gate', 'P7_scientific475_native_gate')
    need(group.admission is admission and group.archived is archived and resume.group is group and matrix.g is group,
         'actual_scientific_import_graph')
    return dict(group=group, matrix=matrix, gate=gate, case_reader=reader(VIEW))


def authority_value(x, value):
    need(value['kind'] == 'axone_P7_scientific_runtime_authority' and value['schema_version'] == 1 and
         value['runtime_execution_allowed'] is True and value['automatic_native_retry_allowed'] is False and
         value['operational_root'] == x.source['root_commit'] and value['operational_bin'] == x.source['bin_commit'] and
         value['compiled_execution_root'] == ROOT and value['cases'] == 16740 and value['groups'] == 1674 and
         value['scope'] == x.scope.summary(), 'full_published_runtime_authority')
    return value


def runtime_authority(x):
    need(AUTHORITY.is_file(), 'published_runtime_authority_required')
    value = authority_value(x, read(AUTHORITY))
    # Publication commit is a separate transport reference, avoiding an
    # impossible self-reference inside the committed authority JSON.
    published = read(AUTHORITY_REFERENCE)
    need(published['kind'] == 'axone_P7_scientific_runtime_publication_reference' and
         published['workspace_path'] == 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/runtime-authority-v2.json' and
         AUTHORITY.read_bytes() == blob(CACHE/'Bin', published['bin_commit'], published['workspace_path']),
         'runtime_authority_git_bytes')
    proof_path = D/'Reviews/p7-scientific-operations475-01/verification.json'
    proof, owner = read(proof_path), read(proof_path.with_name('owner.json'))
    job = C/'p7-scientific-operations475-job-01'
    identity, request, closed = [read(job/name) for name in ('owned-process.json', 'request.json', 'result.json')]
    entry = record(C/'qualify-scientific-operations475.py')
    need(value['closed_operational_qualification'] == record(proof_path) and natural(owner) and
         owner == closed and identity['job_name'] == request['job_name'] == owner['job_name'] and
         identity['creation_filetime'] == owner['process_times']['creation_filetime'] and
         int(owner['process_times']['exit_filetime']) > int(identity['creation_filetime']) and
         request['entry'] == dict(path=entry['path'], size=entry['bytes'], sha256=entry['sha256']) and
         request['working_directory'] == str(job) and request['arguments'] == ['--worker'] and
         (request['memory_bytes'], request['maximum_processes'], request['maximum_wall_seconds']) == (3*GIB, 16, 3600) and
         Path(entry['path']).read_bytes() == (OWN/'qualify-scientific-operations475.py').read_bytes() and
         proof['complete'] is True and proof['finished'] is True and
         proof['producer_root'] == x.source['root_commit'] and proof['producer_bin'] == x.source['bin_commit'] and
         proof['source_tests'] == dict(tests_run=4, failures=0, errors=0, skipped=0) and
         proof['actual_actor_probes_completed'] == 4 and proof['actual_parent_kernel_probe_passed'] is True,
         'closed_actual_operational_qualification_required')
    evidence = {str(path):record(path) for path in (AUTHORITY, AUTHORITY_REFERENCE, proof_path,
        proof_path.with_name('owner.json'), job/'owned-process.json', job/'request.json', job/'result.json')}
    if x.runtime_authorization is not None:
        need(x.runtime_authorization == evidence, 'runtime_authority_changed_after_admission')
    x.runtime_authorization = evidence
    x.refs.update(evidence)
    return value


def actor_main(role):
    x = source_binding()
    need(role in ACTORS and Path(sys.argv[0]).resolve() == x.entry_paths[role], 'actual_declared_actor')
    op = x.ctrl.legacy().operations();folder = Path.cwd()
    if sys.argv[1:] == ['--source-role-probe']:
        op.require_self(x.p, folder, x.entry_paths[role], (GIB, 8, 300))
        with installed(x) as bundle:
            loaded = modules(x);apply_loader(x)
            need(bundle.MAXIMUM_MEMBERS == 128 and x.control_capacity.PROFILE['maximum_members'] == 64, 'actual_science128_control64')
            result = dict(role=role, entry=record(x.entry_paths[role]), kernel_job_verified=True,
                          scope=x.scope.summary(), maximum_members=128, control_maximum_members=64, models_executed=False,
                          runtime_execution_authorized=False, base_file=loaded[role].__file__)
        unchanged(x);print(json.dumps(result));return 0
    if role == 'group' and sys.argv[1:] == ['--slot-kernel-probe']:
        op.require_self(x.p, folder, x.entry_paths[role], (2*GIB, 16, 86700))
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(x.entry_paths['gate']), '--parent-job-probe'],
                                capture_output=True, timeout=120, creationflags=0x08000000)
        need(result.returncode == 0, 'real_parent_kernel_probe_child');value = json.loads(result.stdout)
        need(value['slot_job_membership_observed'] is True and value['models_executed'] is False, 'real_parent_kernel_probe')
        print(json.dumps(value));return 0
    if role == 'gate' and sys.argv[1:] == ['--parent-job-probe']:
        print(json.dumps(dict(actual_parent(x), models_executed=False)));return 0
    runtime_authority(x)
    parent = actual_parent(x) if role == 'gate' else None
    if role != 'gate':
        request = read(folder/'request.json')
        budget = (request['memory_bytes'], request['maximum_processes'], request['maximum_wall_seconds'])
        allowed = {'group': {(2*GIB, 16, 86700), (22*GIB, 64, 216000), (24*GIB, 64, 216600)},
                   'matrix': {(24*GIB, 64, 604800), (3*GIB, 16, 40000), (26*GIB, 64, 604800)},
                   'case_reader': {(2*GIB, 8, 3600)}}
        need(budget in allowed[role], 'declared_runtime_actor_budget')
        op.require_self(x.p, folder, x.entry_paths[role], budget)
    with installed(x, parent=parent):
        loaded = modules(x);apply_loader(x)
        result = loaded[role].main()
    unchanged(x);return result
