"""Read physical full-P7 artifacts before control and bind the closed 1+10.

No process is launched, no primary claim is made, and no scientific admission
is issued. Postflight requires the existing full independent aggregate reader.
The operational caller must run this reader inside a bounded Windows Job.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path, PureWindowsPath
import re
import stat

import full_bound_p7_repaired_artifacts as artifacts
import full_bound_p7_codegen_recovery as recovery
import p7_common_corpus as common
import p7_recovered_control_runtime_bridge as bridge
from Scripts.StructTrain.TimeLearner.runtime import build_flags, file_record, source_closure

C = artifacts.C
D = artifacts.D
ARTIFACT_OWNER = C/'p7-codegen451-completion-owner-02/result.json'
ARTIFACT_PROOF = D/'Reviews/p7-codegen451-completion-02/verification.json'
ARTIFACT_IDENTITY = C/'p7-codegen451-completion-job-02/owned-process.json'
ARTIFACT_MANIFEST = D/'Reviews/p7-codegen451-01/runtime.json'
RESOLVED = D/'Reviews/full-bound-p7411-admission-02/resolved-build-policy.json'
BUILD_RECORDS = frozenset(('base-source-before.json','build-plan.json','build-inputs.json','source-bridge.json',
    'extension-source-files.json','extension-source-origin.json','common-corpus-binding.json',
    'listing-source-plan.json','linked-inventory.json','linked-tests.stdout.log','linked-tests.stderr.log',
    'compiler-environment.json','compile-result.json','compile.rsp','link-result.json','link-inputs.rsp',
    'canonical-extension.obj'))
MIB = 1024**2


def need(condition, reason):
    if not condition:raise ValueError('P7_runtime_guard_'+reason)


def natural(job):
    times = job['process_times']
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and
        type(job['returncode']) is int and job['returncode'] == 0 and job['all_processes_closed'] is True and
        job['descendants_terminated'] is False and type(times['creation_filetime']) is str and
        type(times['exit_filetime']) is str and times['creation_filetime'].isdigit() and
        times['exit_filetime'].isdigit() and 0 < int(times['creation_filetime']) < int(times['exit_filetime']))


def closed(owner_ref, identity_ref, proof_path, io):
    owner = io.bound(owner_ref);identity = io.bound(identity_ref)
    need(owner['complete'] is True and owner['finished'] is True and natural(owner['owned_job']) and
        owner['models_executed'] is False and owner['scientific_P7_admitted'] is False, 'closed_owner')
    job = owner['owned_job']
    need(type(identity['pid']) is int and identity['pid'] > 0 and
        identity['creation_filetime'] == job['process_times']['creation_filetime'] and
        identity['job_name'] == job['job_name'], 'original_worker_identity')
    proof_ref = artifacts.ref(owner['verification'],proof_path)
    proof = io.bound(proof_ref)
    need(proof['complete'] is True and proof['finished'] is True, 'finished_proof')
    return owner,proof,proof_ref


def preflight(spec, io):
    """Rehash actual closed inputs; prospective manifests still launch nothing."""
    need(type(spec) is dict and set(spec) == {'kind','schema_version','artifact_owner','artifact_worker_identity',
        'build_owner','build_worker_identity','artifact_source','resolved_build_policy','cache','compiler_info','supervisor',
        'recovered_context','timeout','lifecycle','completion_source'} and
        spec['kind'] == 'axone_P7_recovered_control_runtime_guard_request' and type(spec['schema_version']) is int and
        spec['schema_version'] == 1, 'request_schema')
    refs = {key:artifacts.ref(spec[key],path) for key,path in (
        ('artifact_owner',ARTIFACT_OWNER),('artifact_worker_identity',ARTIFACT_IDENTITY),
        ('build_owner',artifacts.OWNER),('build_worker_identity',artifacts.JOB_IDENTITY),
        ('artifact_source',C/'p7-codegen451-source-01/source.json'),
        ('resolved_build_policy',RESOLVED),
        ('recovered_context',D/'Reviews/p7-codegen451-01/recovered-codegen-context.json'),
        ('completion_source',C/'p7-codegen451-completion-source-02/source.json'),
        ('timeout',artifacts.BUILD/'compiler-auxiliary-timeout.json'),
        ('lifecycle',artifacts.BUILD/'compiler-auxiliary-lifecycle.json'))}
    owner,admission,admission_ref = closed(refs['artifact_owner'],refs['artifact_worker_identity'],ARTIFACT_PROOF,io)
    need(admission['kind']=='axone_retained_P7_codegen_completed_artifact_receipt' and
        admission['original_artifact_owner_promoted'] is False and admission['corrected_metadata_key_only'] is True and
        admission['original_physical_audit_reexecuted'] is True and
        admission['original_runtime_bytes_and_fingerprint_preserved'] is True and
        admission['original_saves_checked_without_rewriting']==3 and admission['old_source_suites_repeated'] is False and
        admission['retained_source_tests']==dict(tests_run=8,failures=0,errors=0,skipped=0),
        'closed_completion_without_relabelling_failed_artifact')
    need(refs['build_owner']==recovery.NEGATIVE_OWNER,'exact_negative_build_owner')
    negative_owner=io.bound(refs['build_owner']);negative_identity=io.bound(refs['build_worker_identity'])
    build_ref=artifacts.ref(negative_owner['verification'],artifacts.PROOF)
    need(build_ref==recovery.NEGATIVE_PROOF,'exact_negative_build_proof')
    negative=io.bound(build_ref)
    records=admission['closed_build_records']
    origin=recovery.origin(negative_owner,negative,negative_identity,io.bound(refs['timeout']),io.bound(refs['lifecycle']),
        io.bound(records['compile-result.json']),io.bound(records['link-result.json']),io.bound(records['linked-inventory.json']))
    build=io.bound(refs['recovered_context'])
    need(build['original_negative_origin']==origin==admission['original_negative_origin'] and
        admission['original_build_owner_promoted'] is False and admission['compiler_or_linker_replayed'] is False and
        admission['build_owner'] == refs['build_owner'] and
        admission['build_proof'] == build_ref and admission['build_worker_identity'] == refs['build_worker_identity'],
        'artifact_to_same_negative_build')
    manifest_ref = artifacts.ref(admission['runtime_manifest'],ARTIFACT_MANIFEST)
    manifest = io.bound(manifest_ref)
    flags = manifest['build_flags']
    artifact_source = io.bound(refs['artifact_source'])
    need(artifact_source['root_commit'] == admission['runtime_producer_root'] and
        artifact_source['bin_commit']==admission['runtime_producer_bin'] and
        admission['runtime_producer_source']==refs['artifact_source'] and
        artifact_source['entry_record']['sha256'] == flags['artifact_controller_sha256'], 'artifact_physical_producer')
    controller_ref = dict(path=str(C/'admit-retained-codegen451.py'),**artifact_source['entry_record'])
    io.hash_bound(controller_ref)
    completion_source=io.bound(refs['completion_source'])
    need(completion_source['root_commit']==admission['producer_root'] and
        completion_source['entry_record']==admission['completion_controller_record'],'completion_physical_producer')
    completion_controller_ref=dict(path=str(C/'finish-retained-codegen451.py'),**completion_source['entry_record'])
    io.hash_bound(completion_controller_ref)
    failed_artifact_owner=io.bound(admission['original_artifact_owner'])
    failed_artifact_proof=io.bound(admission['original_artifact_failure'])
    need(failed_artifact_owner['finished'] is True and failed_artifact_owner['complete'] is False and
        failed_artifact_owner['verification']==admission['original_artifact_failure'] and
        failed_artifact_proof['finished'] is True and failed_artifact_proof['complete'] is False and
        failed_artifact_proof['new_source_tests']==admission['retained_source_tests'] and
        failed_artifact_proof['error'].rstrip().endswith("KeyError: 'build_worker_identity'"),
        'failed_original_artifact_preserved')
    need(flags['closed_build_owner_sha256'] == refs['build_owner']['sha256'] and
        flags['closed_build_proof_sha256'] == build_ref['sha256'], 'artifact_closed_build_digests')
    need(set(records) == BUILD_RECORDS, 'complete_build_records')
    for name,ref in records.items():
        # A successful listing's stderr may be an honestly empty file.
        need(set(ref) == {'path','bytes','sha256'} and bridge.win(ref['path']) == artifacts.BUILD/name and
            type(ref['bytes']) is int and 0 <= ref['bytes'] <= 1024**3 and
            type(ref['sha256']) is str and re.fullmatch('[0-9a-f]{64}',ref['sha256']), 'build_file_reference')
        io.hash_bound(ref)
    need(flags['source_corpus_inventory_sha256'] == records['extension-source-files.json']['sha256'] and
        flags['linked_inventory_sha256'] == records['linked-inventory.json']['sha256'], 'artifact_source_and_linked_digests')
    resolved = io.bound(refs['resolved_build_policy'])
    cache = artifacts.ref(spec['cache'],bridge.win(resolved['build'])/'CMakeCache.txt')
    io.hash_bound(cache)
    base_flags = io.flags(cache['path'])
    supervisor = artifacts.ref(spec['supervisor'],bridge.win(manifest['windows_source_root'])/
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py')
    io.hash_bound(supervisor)
    compiler,compiler_info = io.compiler(cache['path'],supervisor['path'])
    info_ref = artifacts.ref(spec['compiler_info'],bridge.win(compiler_info['path']))
    need(bridge.content(compiler_info) == {'bytes':info_ref['bytes'],'sha256':info_ref['sha256']} and
        compiler == manifest['compiler'], 'physical_resolved_compiler')
    io.hash_bound(info_ref)
    ctx = bridge.admit_artifact(manifest,admission,build,base_flags=base_flags,
        supervisor=dict(path=supervisor['path'],size=supervisor['bytes'],sha256=supervisor['sha256']),compiler_info=compiler_info)
    need(io.source(ctx['source_root']) == ctx['source_closure'], 'physical_execution_source')
    for row in (ctx['compiler'],ctx['windows_backend']):
        io.hash_bound(dict(path=row['path'],bytes=row['size'],sha256=row['sha256']))
    need(io.runtime(str(bridge.ARTIFACT_RUNTIME)) == ctx['runtime_inventory'], 'physical_artifact_inventory')
    scoped = io.bound(records['extension-source-files.json'],32*MIB)
    location = dict(directory=Path(ctx['common_corpus_directory']),external_to_build_output=True,contract=resolved['common_corpus'])
    need(resolved['common_corpus']['directory'] == ctx['common_corpus_directory'] and
        io.corpus(location,scoped['root'],scoped['Bin']) == build['common_corpus'], 'physical_common_corpus')
    plan_path = artifacts.full.CONTROL.removeprefix('Bin/')
    need(plan_path in scoped['Bin'], 'full_control_plan_in_corpus')
    plan_ref = dict(path=str(bridge.win(ctx['common_corpus_directory'])/'Bin'/plan_path),**scoped['Bin'][plan_path])
    plan = io.bound(plan_ref)
    need(plan['source_model_count'] == 310 and plan['source_task_count'] == 16740 and
        plan['case_ids'] == list(bridge.CASES) and plan['parallel_workers'] == 10 and
        type(plan['controlled_condition_id']) is str and plan['controlled_condition_id'], 'full_control_plan')
    condition = plan['controlled_condition_id']
    family = 'p7wc-'+ctx['execution_root'][:8]+'-'+hashlib.sha256(condition.encode()).hexdigest()[:12]
    refs.update(artifact_proof=admission_ref,build_proof=build_ref,runtime_manifest=manifest_ref,
        cache=cache,supervisor=supervisor,compiler_info=info_ref,control_plan=plan_ref,artifact_controller=controller_ref,
        completion_controller=completion_controller_ref,original_artifact_owner=admission['original_artifact_owner'],
        original_artifact_failure=admission['original_artifact_failure'])
    for ref in [*refs.values(),*records.values()]:io.hash_bound(ref)
    need(io.source(ctx['source_root']) == ctx['source_closure'] and io.flags(cache['path']) == base_flags,
        'source_or_cache_changed_during_preflight')
    return dict(kind='axone_P7_control_runtime_preflight',schema_version=1,complete=True,context=ctx,
        input_references=copy.deepcopy(refs),closed_build_records=copy.deepcopy(records),
        controlled_condition_id=condition,control_family=family,
        prospective_control_fingerprint=bridge.prospective_gate(ctx,str(D/'Runtime'/(family+'-s0-01')),
            loader_environment=ctx['artifact_loader_environment'])['runtime_fingerprint'],
        physical_inputs_rehashed=True,closed_artifact451_and_negative449_bound=True,models_executed=False,
        compiler_executed=False,native_execution_authorized=False,scientific_P7_admitted=False)


def postflight(spec, before, execution_reference, io, *, aggregate_readback):
    """Require the real existing aggregate and bind every captured private copy."""
    need(preflight(spec,io) == before, 'preflight_changed')
    family = before['control_family'];ctx = before['context']
    execution_ref = artifacts.ref(execution_reference,D/'Seals'/(family+'-execution-01')/'pointer.archive.json')
    pointer = io.bound(execution_ref)
    need(pointer['attempt_relative'] == 'Experiments/'+family+'-execution-01', 'execution_pointer_scope')
    execution = D/pointer['attempt_relative']
    report = io.json(str(execution/'result.json'))
    need(set(report['cases']) == set(bridge.CASES), 'execution_all_cases')
    controls = {};pointers = [];documents = [(str(execution/'result.json'),report)]
    for case in bridge.CASES:
        suffix = 's0' if case == 'serial_0' else 'p'+case.split('_')[1]
        attempt = family+'-'+suffix+'-01'
        ref = artifacts.ref(report['cases'][case]['native_pointer'],D/'Seals'/attempt/'pointer.archive.json')
        native = io.bound(ref)
        pointers.append((ref,native))
        need(native['attempt_relative'] == 'NativeChecks/'+attempt, 'native_pointer_scope')
        gate = D/native['attempt_relative']
        manifest = io.json(str(gate/'runtime.json'))
        boundary = io.json(str(gate/'native-gate/process/boundary-loaded-files.json'))
        loaded = io.json(str(gate/'native-gate/process/loaded-files.json'))
        documents += [(str(gate/'runtime.json'),manifest),
            (str(gate/'native-gate/process/boundary-loaded-files.json'),boundary),
            (str(gate/'native-gate/process/loaded-files.json'),loaded)]
        bridge.captured_files(ctx,manifest,ctx['runtime_inventory'],boundary,loaded)
        for row in [*boundary,*loaded]:io.hash_bound(dict(path=row['path'],bytes=row['size'],sha256=row['sha256']))
        controls[case] = dict(manifest=manifest,inventory=io.runtime(str(D/'Runtime'/attempt)),boundary=boundary,loaded=loaded)
    binding = bridge.all_controls(ctx,controls)
    # This callback must be the frozen full aggregate readback, not a summary loader.
    # It seals the same actual observations after the extra role/content checks.
    aggregate = aggregate_readback(Path(str(D)),Path(execution_ref['path']))
    need(aggregate['kind'] == 'axone_robustness_window_control_analysis' and all(aggregate[key] is True for key in (
        'analysis_complete','group_execution_accepted_for_P7_control','independent_group_audit_complete',
        'independent_raw_artifact_readback','live_quantity_registry_rechecked')) and
        aggregate['actual_native_cases'] == 11 and aggregate['maximum_verified_workers'] == 10 and
        aggregate['source_model_count'] == 310 and aggregate['source_task_count'] == 16740 and
        aggregate['source_commit'] == ctx['execution_root'] and aggregate['source_closure'] == ctx['source_closure'] and
        aggregate['controlled_condition_id'] == before['controlled_condition_id'] and
        aggregate['runtime_inventory'] == ctx['runtime_inventory'] and
        aggregate['prospective_runtime_sha256'] == before['prospective_control_fingerprint'] and
        all(aggregate[key] is False for key in ('models_executed','training_performed','calibration_performed',
                                              'scientific_group_execution_accepted','runtime_execution_authorized')),
        'real_complete_independent_aggregate')
    need(all(io.bound(ref) == value for ref,value in pointers) and
         all(io.json(path) == value for path,value in documents), 'control_metadata_changed_during_aggregate')
    need(preflight(spec,io) == before and io.bound(execution_ref) == pointer, 'inputs_changed_during_postflight')
    return dict(kind='axone_P7_artifact_bound_control_readback',schema_version=1,complete=True,
        artifact_bound_control_accepted=True,execution_reference=copy.deepcopy(execution_ref),runtime_bridge=binding,
        independent_aggregate=aggregate,all_eleven_physical_copies_rehashed=True,
        artifact451_and_negative449_rechecked=True,models_executed=False,compiler_executed=False,
        native_execution_authorized=False,scientific_P7_admitted=False)


class PhysicalEvidence:
    """Bounded real-file adapter. Call only in the declared contained server reader."""
    @staticmethod
    def regular(path):
        path = Path(path)
        need(path.is_absolute() and '..' not in path.parts,'physical_absolute_path')
        for member in (path,*path.parents):
            value = member.lstat()
            need(not value.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,'physical_reparse_path')
        need(path.is_file(),'physical_regular_file')
        return path

    def hash_bound(self, ref):
        path = self.regular(ref['path']);first = path.stat()
        need(type(ref['bytes']) is int and 0 <= ref['bytes'] <= 1024**3 and first.st_size == ref['bytes'],'physical_size')
        with path.open('rb') as stream:sha = hashlib.file_digest(stream,'sha256').hexdigest()
        last = path.stat()
        need((first.st_ino,first.st_size,first.st_mtime_ns) == (last.st_ino,last.st_size,last.st_mtime_ns) and
            sha == ref['sha256'],'physical_hash_or_concurrent_change')

    def bound(self, ref, maximum=MIB):
        need(ref['bytes'] <= maximum,'bounded_json')
        self.hash_bound(ref);raw = Path(ref['path']).read_bytes()
        need(len(raw) == ref['bytes'] and hashlib.sha256(raw).hexdigest() == ref['sha256'],'json_changed_during_read')
        def pairs(rows):
            result = {}
            for key,value in rows:
                need(key not in result,'duplicate_json_key');result[key] = value
            return result
        value = json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda value:need(False,'nonfinite_json'))
        self.hash_bound(ref)
        return value

    def json(self, path):
        path = self.regular(path)
        need(path.stat().st_size <= MIB,'bounded_json')
        return self.bound(dict(path=str(path),bytes=path.stat().st_size,sha256=file_record(path)['sha256']))

    def runtime(self, root):
        root = Path(root);self.regular(root/bridge.EXE)
        result = {};total = 0
        for path in root.rglob('*'):
            need(not path.is_symlink() and not path.is_junction(),'runtime_reparse_member')
            if path.is_file():
                self.regular(path);row = file_record(path);total += row['size']
                need(len(result) < 130 and total <= 1024**3,'runtime_inventory_budget')
                ref = dict(path=row['path'],bytes=row['size'],sha256=row['sha256']);self.hash_bound(ref)
                result[path.relative_to(root).as_posix()] = {key:ref[key] for key in ('bytes','sha256')}
        return bridge.inventory(result)

    source = staticmethod(lambda path:source_closure(Path(path)))
    flags = staticmethod(lambda path:build_flags(Path(path)))
    corpus = staticmethod(common.inventory)

    @staticmethod
    def compiler(cache, supervisor):
        # Import the exact already file-bound producer; main() is not called.
        spec = importlib.util.spec_from_file_location('P7_guard_frozen_supervisor',supervisor)
        module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.compiler_record(Path(cache),file_record)
