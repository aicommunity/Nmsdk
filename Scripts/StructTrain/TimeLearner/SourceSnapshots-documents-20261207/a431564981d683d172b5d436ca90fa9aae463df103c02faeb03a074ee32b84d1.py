"""Audit a real closed frequency Train, then measure its frozen eight-pattern Test.

This adapter consumes the cold-frequency coordinator's actual layout. It never
creates a pipeline run manifest, relabels a count case, restarts Train or changes
an active queue. Preparation may follow an individual native owner immediately;
native work waits for the exact matrix controller, whose current contract has no
inter-case lock handoff. Physical DATA does not transfer either certificate.
"""
import argparse
from copy import deepcopy
import ctypes
import os
from pathlib import Path, PureWindowsPath
import shutil
import sys
import time
import traceback

sys.dont_write_bytecode = True

from .native_evidence import load, load_json, require
from .runtime import file_record

SOURCE = Path(__file__).resolve().parents[3]
MODULE = 'Scripts.StructTrain.TimeLearner.windows_closed_frequency_recognition'
GIB = 1024**3
CASES = {topology+'-Rs-'+str(f)+'Hz': (topology, f)
         for topology in ('Classic', 'Branch') for f in (2000, 20000)}
RECORDS = ('matrix_request', 'matrix_owner', 'source_job', 'source_native_owner',
           'runtime_manifest', 'stimulus_source')
FIELDS = {'kind', 'schema_version', 'job_id', 'python_root', 'worker_root',
          'case_name', 'expected_job_sha256', *RECORDS, 'archive_root',
          'archive_marker', 'maximum_wait_seconds', 'maximum_whole_seconds',
          'preparation_wall_seconds', 'native_evaluation_wall_seconds',
          'maximum_primary_bytes', 'native_queue'}
PRIOR_RECORDS = ('request', 'outer_owner', 'preparation_owner', 'process_result', 'process_request',
                 'preparation_runtime', 'outer_process_result', 'full_primary_audit',
                 'physical_projection', 'physical_data', 'bootstrap', 'failure')


def _hex(value, size):
    return type(value) is str and len(value) == size and all(c in '0123456789abcdef' for c in value)


def _absolute(value, *, local=False):
    if type(value) is not str or not value or '\0' in value:
        return False
    p = PureWindowsPath(value)
    return (p.is_absolute() and '..' not in p.parts and p != PureWindowsPath(p.anchor)
            and (not local or len(p.drive) == 2 and p.drive[1] == ':'))


def _record(record):
    return (type(record) is dict and set(record) == {'path', 'sha256', 'size'}
            and _absolute(record['path']) and _hex(record['sha256'], 64)
            and type(record['size']) is int and 0 < record['size'] <= 4*GIB)


def validate_request(q):
    """Validate declarations without touching a worker, share or native process."""
    require(type(q) is dict and
            q.get('kind') == 'timelearner_windows_closed_frequency_recognition' and
            type(q.get('schema_version')) is int and q['schema_version'] in (1,2) and
            set(q) == FIELDS | ({'prior_preparation'} if q['schema_version']==2 else set()),
            'closed_frequency_request_schema')
    require(type(q['job_id']) is str and 1 <= len(q['job_id']) <= 60 and
            all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in q['job_id']) and
            _hex(q['python_root'], 40) and _hex(q['expected_job_sha256'], 64) and
            type(q['case_name']) is str and q['case_name'] in CASES, 'closed_frequency_request_identity')
    require(_absolute(q['worker_root'], local=True), 'closed_frequency_worker_root')
    base = PureWindowsPath(q['worker_root'])
    for key in RECORDS:
        require(_record(q[key]) and PureWindowsPath(q[key]['path']).is_relative_to(base),
                'closed_frequency_request_record:'+key)
    require(len({PureWindowsPath(q[k]['path']) for k in RECORDS}) == len(RECORDS),
            'closed_frequency_duplicate_input_role')
    queue = q['native_queue']
    require(type(queue) is dict and set(queue) == {'mode', 'predecessor'} and
            queue['mode'] == 'after_exact_matrix_controller', 'closed_frequency_native_queue_contract')
    previous = queue['predecessor']
    if previous is not None:
        require(type(previous) is dict and set(previous) == {'request', 'owner'} and
                all(_record(previous[k]) and PureWindowsPath(previous[k]['path']).is_relative_to(base/'controls')
                    for k in ('request', 'owner')) and
                PureWindowsPath(previous['request']['path']).name == 'request.json' and
                PureWindowsPath(previous['owner']['path']) ==
                PureWindowsPath(previous['request']['path']).parent/'owner.json' and
                PureWindowsPath(previous['request']['path']).parent != base/'controls'/q['job_id'],
                'closed_frequency_exact_native_predecessor')
    require(_absolute(q['archive_root']) and _record(q['archive_marker']) and
            PureWindowsPath(q['archive_marker']['path']) ==
            PureWindowsPath(q['archive_root'])/'archive.root.json',
            'closed_frequency_explicit_archive_marker')
    require(not PureWindowsPath(q['archive_root']).is_relative_to(base) and
            not base.is_relative_to(PureWindowsPath(q['archive_root'])),
            'closed_frequency_archive_overlaps_worker')
    for key in ('maximum_wait_seconds', 'maximum_whole_seconds', 'preparation_wall_seconds',
                'native_evaluation_wall_seconds', 'maximum_primary_bytes'):
        require(type(q[key]) is int and q[key] > 0, 'closed_frequency_integer_budget:'+key)
    require(q['maximum_wait_seconds'] <= 172800 and q['preparation_wall_seconds'] <= 14400 and
            q['native_evaluation_wall_seconds'] <= 36000 and
            q['maximum_wait_seconds']+2*q['preparation_wall_seconds']+
            3*q['native_evaluation_wall_seconds']+7200 <= q['maximum_whole_seconds'] <= 345600 and
            q['maximum_primary_bytes'] <= 64*GIB, 'closed_frequency_whole_budget')
    if q['schema_version']==2:validate_prior_declaration(q)
    return q


def validate_prior_declaration(q):
    """A fixed earlier preparation, never a filename search or resume flag."""
    prior=q['prior_preparation'];base=PureWindowsPath(q['worker_root'])
    require(type(prior) is dict and set(prior)==set(PRIOR_RECORDS)|{'source_root'} and
            all(_record(prior[k]) for k in PRIOR_RECORDS),'closed_frequency_prior_records')
    old_controls=PureWindowsPath(prior['request']['path']).parent;old_id=old_controls.name
    require(old_controls.parent==base/'controls' and old_id!=q['job_id'] and
            1<=len(old_id)<=60 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-_' for c in old_id),
            'closed_frequency_prior_owned_paths')
    prepared=base/'jobs'/(old_id+'-preparation')
    paths=dict(request=old_controls/'request.json',outer_owner=old_controls/'owner.json',
        preparation_owner=old_controls/'preparation-process/owned-process.json',
        process_result=old_controls/'preparation-process/result.json',
        process_request=old_controls/'preparation-process/request.json',
        preparation_runtime=old_controls/'preparation-runtime.json',
        outer_process_result=old_controls/'preparation-process-result.json',
        full_primary_audit=prepared/'full-primary-audit.json',physical_projection=prepared/'physical-projection.json',
        physical_data=prepared/'physical-model-DATA.json',bootstrap=old_controls/'bootstrap.json',
        failure=old_controls/'exception.json')
    require(all(PureWindowsPath(prior[k]['path'])==v for k,v in paths.items()) and
            len({PureWindowsPath(prior[k]['path']) for k in PRIOR_RECORDS})==len(PRIOR_RECORDS),
            'closed_frequency_prior_exact_file_roles')
    source=prior['source_root']
    require(type(source) is dict and set(source)=={'directory','commit'} and
            _absolute(source['directory'],local=True) and
            PureWindowsPath(source['directory']).is_relative_to(base) and _hex(source['commit'],40) and
            not any(PureWindowsPath(source['directory']).is_relative_to(root) or
                    root.is_relative_to(PureWindowsPath(source['directory']))
                    for root in (old_controls,prepared,base/'controls'/q['job_id'],base/'jobs'/(q['job_id']+'-preparation'))),
            'closed_frequency_prior_python_source_binding')
    return prior


def validate_reuse_request(q,old):
    validate_request(old)
    require(q['schema_version']==2 and old['schema_version']==1 and
            old['job_id']!=q['job_id'] and old['python_root']==q['prior_preparation']['source_root']['commit'] and
            all(q[k]==old[k] for k in FIELDS-{'schema_version','job_id','python_root'}),
            'closed_frequency_prior_request_binding_changed')
    return old


def validate_source_metadata(q, matrix, job, owner, controller, runtime):
    """Bind the frequency case to its original declaration and real owner roles."""
    from .model_identity import canonical_model_sha256 as sha
    from .native_pipeline_worker import validate_job
    base = PureWindowsPath(q['worker_root']); output = PureWindowsPath(matrix.get('output', ''))
    require(matrix.get('kind') == 'timelearner_windows_cold_frequency_matrix' and
            type(matrix.get('schema_version')) is int and matrix['schema_version'] == 1 and
            PureWindowsPath(matrix['worker_root']) == base and output.parent == base/'jobs' and
            _absolute(matrix['sdk'], local=True) and PureWindowsPath(matrix['sdk']).is_relative_to(base) and
            _hex(matrix['source_commit'], 40), 'closed_frequency_actual_matrix')
    rows = matrix.get('cases')
    require(type(rows) is list and len(rows) == 4 and
            {r['name'] for r in rows} == set(CASES), 'closed_frequency_all_declared_cases')
    row = next(r for r in rows if r['name'] == q['case_name'])
    require(type(row['job_file']) is str and PureWindowsPath(row['job_file']).name == row['job_file'] and
            PureWindowsPath(q['source_job']['path']) == output/'frozen-controls'/row['job_file'] and
            PureWindowsPath(q['runtime_manifest']['path']) == output/'runtime.json' and
            PureWindowsPath(q['matrix_owner']['path']) == output/'owner.json' and
            PureWindowsPath(q['source_native_owner']['path']) ==
            output/q['case_name']/'process/owned-process.json', 'closed_frequency_exact_source_roles')
    topology, frequency = CASES[q['case_name']]
    validate_job('train', job)
    config = job['configuration']; policy = config['composite_measurement']['candidate_window_policy']
    require(job['sha256'] == sha({k:v for k,v in job.items() if k != 'sha256'}) == q['expected_job_sha256'] and
            job['schema_version'] == 1 and config['schema_version'] == 9 and
            config['model']['frequency_hz'] == config['stimulus_profile']['frequency_hz'] ==
            row['frequency_hz'] == frequency and config['model']['branch'] is (topology == 'Branch') and
            policy['schema_version'] == 2 and policy['policy_id'] == 'declared-native-envelope-window-v2' and
            policy['coordinate_mode'] == 'declared_native_frame_interval', 'closed_frequency_actual_job')
    for actual in (owner, controller):
        require(type(actual) is dict and type(actual.get('pid')) is int and actual['pid'] > 0 and
                type(actual.get('creation_filetime')) is str and actual['creation_filetime'].isdigit() and
                int(actual['creation_filetime']) > 0 and _absolute(actual.get('executable')),
                'closed_frequency_exact_owner_identity')
    require(set(controller) == {'pid', 'executable', 'creation_filetime'} and
            set(owner) == {'pid', 'executable', 'creation_filetime', 'job_name',
                           'runtime_fingerprint', 'suspended_until_limits_applied'} and
            type(owner['job_name']) is str and owner['job_name'].startswith('Local\\TimeLearner-') and
            owner['suspended_until_limits_applied'] is True and
            (owner['pid'], owner['creation_filetime']) != (controller['pid'], controller['creation_filetime']) and
            owner['runtime_fingerprint'] == runtime['runtime_fingerprint'] and
            PureWindowsPath(owner['executable']) == PureWindowsPath(runtime['executable']['path']) and
            PureWindowsPath(runtime['windows_source_root']) == PureWindowsPath(matrix['sdk']),
            'closed_frequency_native_owner_runtime_binding')
    return dict(output=str(output/q['case_name']), sdk_source=matrix['sdk'],
                frequency_hz=frequency, job_sha256=job['sha256'])


def evaluation_job(q, source_job, model, stimulus, phase):
    """Keep the historical physical two-second protocol at the actual clock."""
    from .model_identity import canonical_model_sha256 as sha
    from .native_pipeline_worker import validate_job
    from .physical_threshold_proposal import CRITERION
    frequency = CASES[q['case_name']][1]
    rows = deepcopy(stimulus['job']['trials']); targets = [r for r in rows if r['label'] == 'target']
    require(len(rows) == 8 and len(targets) == 1 and
            len({r['sample_id'] for r in rows}) == len({r['pattern_hash'] for r in rows}) == 8 and
            stimulus['job']['criterion'] == CRITERION and
            targets[0]['pattern_isi'] == source_job['configuration']['model']['initial_isi'] ==
            model['configuration']['model']['initial_isi'] and
            source_job['configuration']['model']['frequency_hz'] ==
            model['configuration']['model']['frequency_hz'] == frequency,
            'closed_frequency_actual_stimulus_protocol')
    name = q['job_id']+'-'+phase
    for i, row in enumerate(rows):
        # Donor sampling capacity is an explicit clock-only intervention. No
        # event times, channels, patterns, duration or reset policy are changed.
        require(row['duration'] == 2 and type(row['maximum_samples']) is int and row['maximum_samples'] in (4005, 40005) and
                row['reset_policy'] == 'reset_per_trial' and row['record_threshold_potential'] is True and
                row['pattern_hash'] == sha(row['pattern_isi']), 'closed_frequency_complete_evaluation_window')
        row.update(run_id=name, trial_id=name+'/trial-'+str(i), maximum_samples=2*frequency+5)
    job = dict(kind='timelearner_native_physical_model_evaluation_job', schema_version=1,
        owner_class=source_job['owner_class'], implementation_id=model['implementation_id'],
        maximum_model_ticks=8*(2*frequency+4), run_id=name, coverage_policy='per_trial_windows',
        criterion=deepcopy(CRITERION), trials=rows, source_model_data=model)
    job['sha256'] = sha(job); validate_job('physical-model-evaluate', job, (model,))
    return job


def _bound(record):
    p = Path(record['path'])
    require(p.resolve(strict=True) == p and not any(p.is_symlink() or p.is_junction()
            for p in (p, *p.parents)) and file_record(p) == record, 'closed_frequency_bound_file_changed')
    return p


def _archive(q):
    from .external_archive import _root
    _bound(q['archive_marker'])
    root = _root(q['archive_root'])
    require(root == Path(q['archive_root']) and not any(p.is_junction() for p in (root, *root.parents)),
            'closed_frequency_archive_alias')
    return root


def _context(request):
    from .owned_python_job import _source_snapshot
    from .prepared_physical_evaluation import worker_root
    request = Path(request).resolve(strict=True); q = validate_request(load(request))
    base = worker_root(q, explicit_schema=q['schema_version'], legacy_schemas=())
    require(request == base/'controls'/q['job_id']/'request.json' and SOURCE.is_relative_to(base),
            'closed_frequency_owned_paths')
    _source_snapshot(SOURCE, q['python_root'])
    for key in RECORDS: _bound(q[key])
    if q['schema_version']==2:
        for key in PRIOR_RECORDS:_bound(q['prior_preparation'][key])
        validate_reuse_request(q,load(Path(q['prior_preparation']['request']['path'])))
    previous = q['native_queue']['predecessor']
    if previous is not None:
        parent = validate_request(load(_bound(previous['request'])))
        _bound(previous['owner'])
        require(parent['worker_root'] == q['worker_root'] and parent['matrix_request'] == q['matrix_request'] and
                parent['case_name'] != q['case_name'], 'closed_frequency_foreign_native_predecessor')
    _archive(q)
    binding = validate_source_metadata(q, *[load(Path(q[k]['path'])) for k in
        ('matrix_request', 'source_job', 'source_native_owner', 'matrix_owner', 'runtime_manifest')])
    return q, base, request.parent, binding


def _group_closed(api, kernel, owner, *, absent_only=False):
    """Observe the declared named job; an absent object has no surviving members."""
    kernel.OpenJobObjectW.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_wchar_p]
    kernel.OpenJobObjectW.restype = ctypes.c_void_p
    handle = kernel.OpenJobObjectW(4, False, owner['job_name'])  # JOB_OBJECT_QUERY
    if not handle:
        require(ctypes.get_last_error() == 2, 'closed_frequency_job_observation_failed')
        return True
    try: return False if absent_only else not api.pids(handle)
    finally: api.close(handle)


def validate_native_process_request(request, runtime, owner, matrix, source_job, output):
    """Bind the cooperative backend's actual eight arguments, including capture.

    Windows path separators are serialization details. All four path roles
    must still identify their exact declared absolute local paths, in order.
    The capture argument is mandatory; accepting the pre-launch six-argument
    form would fail to bind the files captured from the real native process.
    """
    expected = ['--app-ini', runtime['app_ini']['path'], '--timelearner-train',
                source_job, '--timelearner-output', str(PureWindowsPath(output)/'native'),
                '--timelearner-capture-directory', str(PureWindowsPath(output)/'process')]
    arguments = request.get('arguments')
    require(type(arguments) is list and len(arguments) == len(expected) and
            all(type(v) is str for v in arguments) and arguments[::2] == expected[::2] and
            all(_absolute(actual, local=True) and PureWindowsPath(actual) == PureWindowsPath(declared)
                for actual, declared in zip(arguments[1::2], expected[1::2])) and
            request.get('runtime') == runtime and request.get('job_name') == owner['job_name'] and
            _absolute(request.get('working_directory'), local=True) and
            PureWindowsPath(request['working_directory']) == PureWindowsPath(matrix['runtime']),
            'closed_frequency_actual_native_request_changed')


def _closed_source(q, binding, api, kernel):
    from .windows_stopped_recognition_study import live
    output = Path(binding['output']); owner = load(_bound(q['source_native_owner']))
    require(not live(api, kernel, owner) and _group_closed(api, kernel, owner),
            'closed_frequency_source_group_still_live')
    process = load(output/'process-result.json'); actual = load(output/'process/result.json')
    require(process == actual and process['all_processes_closed'] is True and
            process['job_name'] == owner['job_name'] and process['child_resumed'] is True and
            process['execution'] in ('completed', 'process_error') and process['validity'] == 'valid' and
            process['runtime_provenance'] == 'loaded_files_captured' and
            process['cooperative_capture'] == 'completed', 'closed_frequency_actual_process_not_accepted')
    runtime = load(_bound(q['runtime_manifest'])); matrix = load(_bound(q['matrix_request']))
    request = load(output/'process/request.json')
    validate_native_process_request(request, runtime, owner, matrix, q['source_job']['path'], str(output))
    closed = load(output.parent/(q['case_name']+'-closed.json'))
    require(closed['case'] == q['case_name'] and closed['execution'] == process['execution'] and
            closed['validity'] == 'pending_full_primary_audit' and
            closed['actual_Train_initial_graph_verified'] is True and
            closed['native_execution'] == load(output/'native/execution.json') and
            closed['full_primary_audit_complete'] is False and closed['scientific_verdict'] is None,
            'closed_frequency_actual_case_closure_changed')
    owners = list(output.rglob('owned-process.json'))
    require(len(owners) == 1 and owners[0] == Path(q['source_native_owner']['path']),
            'closed_frequency_unexpected_source_owner')
    return output


def _files(roots):
    files = {}
    for role, root in roots.items():
        for p in Path(root).rglob('*'):
            require(not p.is_symlink() and not p.is_junction(), 'closed_frequency_primary_alias')
            if p.is_file(): files[role+'/'+p.relative_to(root).as_posix()] = p
    return files


def loaded_runtime_records(path):
    """The backend's loaded-files document is a strict JSON array, not an object."""
    rows = load_json(Path(path))
    require(type(rows) is list and rows and all(_record(row) for row in rows) and
            len({PureWindowsPath(row['path']) for row in rows}) == len(rows),
            'closed_frequency_loaded_modules_missing_or_invalid')
    return rows


def validate_prior_process(q,old,outer,owner,result,request,helper,bootstrap,native_runtime):
    """Bind the real earlier Python helper; its nonzero exit stays nonzero."""
    from .runtime import runtime_content_identity,digest_json
    prior=q['prior_preparation'];source=prior['source_root'];controls=PureWindowsPath(prior['request']['path']).parent
    require(type(bootstrap) is dict and set(bootstrap)=={'source','source_commit'} and
            _absolute(bootstrap['source'],local=True) and
            PureWindowsPath(bootstrap['source'])==PureWindowsPath(source['directory']) and
            bootstrap['source_commit']==source['commit']==old['python_root'],
            'closed_frequency_prior_bootstrap_source_changed')
    for identity,fields in ((outer,{'pid','executable','creation_filetime'}),
            (owner,{'pid','executable','creation_filetime','job_name','runtime_fingerprint','suspended_until_limits_applied'})):
        require(type(identity) is dict and set(identity)==fields and type(identity['pid']) is int and identity['pid']>0 and
                _absolute(identity['executable'],local=True) and type(identity['creation_filetime']) is str and
                identity['creation_filetime'].isdigit() and int(identity['creation_filetime'])>0,
                'closed_frequency_prior_process_identity')
    require((outer['pid'],outer['creation_filetime'])!=(owner['pid'],owner['creation_filetime']) and
            owner['suspended_until_limits_applied'] is True and type(owner['job_name']) is str and
            owner['job_name'].startswith('Local\\TimeLearner-'),'closed_frequency_prior_distinct_owned_helper')
    require(type(helper) is dict and _record(helper.get('executable')) and
            helper.get('compiler')==helper['executable'] and helper.get('app_ini')==prior['request'] and
            _record(helper.get('windows_backend')) and PureWindowsPath(helper['windows_backend']['path'])==
            PureWindowsPath(source['directory'])/'Scripts/StructTrain/TimeLearner/windows_process.py' and
            helper['windows_backend']['sha256']==native_runtime['windows_backend']['sha256'],
            'closed_frequency_prior_helper_runtime_roles')
    expected=deepcopy(native_runtime)
    expected.update(executable=helper['executable'],compiler=helper['executable'],app_ini=prior['request'],
        resolved_libraries=[],loaded_process_files=None,windows_backend=helper['windows_backend'],
        build_flags=dict(native_runtime['build_flags'],role='closed_frequency_full_audit_projection_archive',
                         python_source_root=old['python_root']))
    expected['runtime_identity']=runtime_content_identity(expected)
    expected['runtime_fingerprint']=digest_json(expected['runtime_identity'])
    require(helper==expected and owner['runtime_fingerprint']==helper['runtime_fingerprint'] and
            all(PureWindowsPath(p['executable'])==PureWindowsPath(helper['executable']['path']) for p in (outer,owner)),
            'closed_frequency_prior_helper_runtime_changed')
    fields={'runtime','arguments','working_directory','memory_bytes','maximum_processes','maximum_wall_seconds','job_name','cancel_file'}
    arguments=request.get('arguments') if type(request) is dict else None
    require(type(request) is dict and set(request)==fields and request['runtime']==helper and
            type(arguments) is list and len(arguments)==5 and arguments[:4]==['-B','-m',MODULE,'--primary-worker'] and
            _absolute(arguments[4],local=True) and PureWindowsPath(arguments[4])==PureWindowsPath(prior['request']['path']) and
            _absolute(request['working_directory'],local=True) and
            PureWindowsPath(request['working_directory'])==PureWindowsPath(source['directory']) and
            type(request['memory_bytes']) is int and request['memory_bytes']==16*GIB and
            type(request['maximum_processes']) is int and request['maximum_processes']==16 and
            type(request['maximum_wall_seconds']) is int and request['maximum_wall_seconds']==old['preparation_wall_seconds'] and
            request['job_name']==owner['job_name'] and _absolute(request['cancel_file'],local=True) and
            PureWindowsPath(request['cancel_file'])==controls/'cancel.request',
            'closed_frequency_prior_preparation_request_changed')
    require(type(result) is dict and result.get('kind')=='timelearner_windows_process_result' and
            type(result.get('schema_version')) is int and result['schema_version']==1 and
            result.get('execution') in ('completed','process_error') and result.get('validity')=='valid' and
            type(result.get('returncode')) is int and
            ((result['execution']=='completed' and result['returncode']==0) or
             (result['execution']=='process_error' and result['returncode']!=0 and result.get('reason')=='nonzero_exit')) and
            result.get('all_processes_closed') is True and result.get('child_resumed') is True and
            result.get('runtime_provenance')=='loaded_files_captured' and
            result.get('cooperative_capture')=='not_requested' and result.get('job_name')==owner['job_name'] and
            type(result.get('observed_module_files')) is int and result['observed_module_files']>0 and
            result.get('scientific_verdict') is None,'closed_frequency_prior_helper_result_not_closed')
    return dict(prior_process_execution=result['execution'],prior_process_returncode=result['returncode'],
                prior_process_outcome_unchanged=True,helper_runtime_fingerprint=helper['runtime_fingerprint'])


def _prior_context(q,api,kernel):
    from .windows_stopped_recognition_study import live
    from .owned_python_job import _source_snapshot
    from .process_runner import verify_runtime
    from .model_identity import canonical_model_sha256 as sha
    from .runtime import source_closure
    prior=q['prior_preparation']
    for key in PRIOR_RECORDS:_bound(prior[key])
    old=validate_reuse_request(q,load(Path(prior['request']['path'])))
    outer=load(Path(prior['outer_owner']['path']));owner=load(Path(prior['preparation_owner']['path']))
    require(not live(api,kernel,outer) and not live(api,kernel,owner) and
            _group_closed(api,kernel,owner,absent_only=True),'closed_frequency_prior_preparation_still_live')
    source=Path(prior['source_root']['directory'])
    require(source!=SOURCE and source.resolve(strict=True)==source,'closed_frequency_prior_source_alias_or_current_actor')
    snapshot=_source_snapshot(source,prior['source_root']['commit'])
    result=load(Path(prior['process_result']['path']));helper=load(Path(prior['preparation_runtime']['path']))
    require(result==load(Path(prior['outer_process_result']['path'])),'closed_frequency_prior_result_receipts_differ')
    native_runtime=load(_bound(q['runtime_manifest']));verify_runtime(native_runtime)
    require(source_closure(Path(native_runtime['windows_source_root']))==native_runtime['source_closure'],
            'closed_frequency_reuse_native_sdk_changed')
    proof=validate_prior_process(q,old,outer,owner,result,load(Path(prior['process_request']['path'])),helper,
        load(Path(prior['bootstrap']['path'])),native_runtime)
    failure=load(Path(prior['failure']['path']))
    require(failure.get('no_automatic_Train_or_native_retry') is True and failure.get('scientific_verdict') is None and
            (result['execution']=='completed' or failure.get('reason')=='closed_frequency_full_preparation_failed'),
            'closed_frequency_prior_failure_scope_changed')
    _bound(helper['windows_backend']);verify_runtime(helper)
    loaded=loaded_runtime_records(Path(prior['process_result']['path']).parent/'loaded-files.json')
    require(len(loaded)==result['observed_module_files'] and any(
            PureWindowsPath(r['path'])==PureWindowsPath(helper['executable']['path']) and
            all(r[k]==helper['executable'][k] for k in ('size','sha256')) for r in loaded),
            'closed_frequency_prior_loaded_helper_missing')
    for record in loaded:_bound(record)
    proof.update(old_python_source=prior['source_root'],old_python_snapshot_sha256=sha(snapshot),
                 old_python_files_checked=len(snapshot),original_supervisor_missing=True,
                 original_preparation_main_missing=True,original_preparation_named_group_missing=True)
    return old,proof


def validate_reuse_phases(q,job,execution,audit,projection,data):
    """Pinned phase receipts bind semantic digests separately from file hashes."""
    from .model_identity import canonical_model_sha256 as sha
    require(all(type(v) is dict for v in (job,execution,audit,projection,data)) and
            type(audit.get('full_primary_audit')) is dict and
            type(audit['full_primary_audit'].get('training_audit')) is dict and
            type(data.get('source_boundary')) is dict and type(data.get('configuration')) is dict and
            type(data['configuration'].get('model')) is dict,'closed_frequency_prior_phase_objects')
    audited=audit['full_primary_audit'];training=audited['training_audit']
    complete=audit.get('completed_boundary')
    require(audit.get('full_primary_audit_complete') is True and
            audit.get('process_and_named_group_closed') is True and audit.get('original_outcome_unchanged') is True and
            audit.get('pipeline_run_manifest_created') is False and audit.get('scientific_verdict') is None and
            type(complete) is bool and complete is audited.get('completed_boundary') is execution.get('completed_boundary') and
            audit.get('training_outcome')==audited.get('training_outcome')==execution.get('training_outcome') and
            ((complete and audit['training_outcome'] in ('exact','search_unresolved')) or
             (not complete and audit['training_outcome']=='budget_exhausted')) and
            execution.get('job_sha256')==job['sha256']==q['expected_job_sha256'] and
            training.get('model_revision')==execution.get('model_revision') and _hex(training.get('model_revision'),64),
            'closed_frequency_prior_full_audit_incomplete_or_changed')
    require(projection.get('kind')=='timelearner_physical_DATA_projection' and
            type(projection.get('schema_version')) is int and projection['schema_version']==1 and
            projection.get('source')==audit['source_package'] and projection.get('source_unchanged') is True and
            projection.get('source_history_retained_separately') is True and
            all(projection.get(k) is False for k in ('source_training_evidence_checked','native_import_verified',
                                                    'training_certificate_transferred','calibration_confirmed')) and
            projection.get('scientific_verdict') is None and projection.get('source_boundary')==data.get('source_boundary') and
            projection.get('model_revision')==data.get('model_revision')==training['model_revision'] and
            projection.get('physical_model_data_sha256')==data.get('sha256')==sha({k:v for k,v in data.items() if k!='sha256'}) and
            data['source_boundary'].get('sha256')==execution.get('package_sha256') and
            data['source_boundary'].get('model_revision')==execution['model_revision'] and
            data.get('implementation_id')==job['implementation_id'] and
            data.get('certificate') is None and data.get('conversion_record') is None,
            'closed_frequency_prior_projection_semantic_binding')
    model=data['configuration']['model'];declared=job['configuration']['model'];frequency=CASES[q['case_name']][1]
    require(model['frequency_hz']==declared['frequency_hz']==execution['frequency_hz']==frequency and
            model['branch'] is declared['branch'] and model['initial_isi']==declared['initial_isi'],
            'closed_frequency_prior_DATA_clock_or_case_changed')
    return projection['model_revision']


def _copy_verified(record,destination):
    source=_bound(record);destination=Path(destination)
    require(not destination.exists(),'closed_frequency_reuse_destination_exists')
    with source.open('rb') as reader,destination.open('xb') as writer:
        shutil.copyfileobj(reader,writer,1024**2);writer.flush();os.fsync(writer.fileno())
    copied=file_record(destination)
    require(_bound(record)==source and copied['size']==record['size'] and copied['sha256']==record['sha256'],
            'closed_frequency_reuse_copy_changed')
    return copied


def _reuse_preparation(q,prepared,output,job,runtime,api,kernel):
    from .native_pipeline_worker import _artifact_records
    from .physical_model_data_evidence import audit_physical_model_data
    from .windows_stopped_recognition_study import write
    prior=q['prior_preparation'];old,proof=_prior_context(q,api,kernel);native=output/'native'
    audit=load(_bound(prior['full_primary_audit']));execution=load(native/'execution.json')
    require(audit['source_execution']==file_record(native/'execution.json') and
            audit['source_package']==file_record(native/execution['package_path']) and
            audit['source_native_owner']==q['source_native_owner'] and
            audit['actual_process_result']==file_record(output/'process-result.json') and
            audit['original_case_closure']==file_record(output.parent/(q['case_name']+'-closed.json')),
            'closed_frequency_prior_audited_source_changed')
    names=_artifact_records(native,execution)
    projection=load(_bound(prior['physical_projection']));data=load(_bound(prior['physical_data']))
    require(projection['output']==prior['physical_data'],'closed_frequency_prior_DATA_file_changed')
    revision=validate_reuse_phases(q,job,execution,audit,projection,data)
    audit_physical_model_data(data,frozen=False)
    copied=_copy_verified(prior['physical_data'],prepared/'physical-model-DATA.json')
    _copy_verified(prior['full_primary_audit'],prepared/'full-primary-audit.json')
    rebound=deepcopy(projection);rebound['output']=copied
    write(prepared/'physical-projection.json',rebound)
    proof.update(kind='timelearner_windows_closed_frequency_preparation_reuse',schema_version=1,
        prior_preparation=prior,current_request_python_root=q['python_root'],original_request_python_root=old['python_root'],
        source_job=q['source_job'],source_runtime=q['runtime_manifest'],source_model_revision=revision,
        source_runtime_fingerprint=runtime['runtime_fingerprint'],source_clock_hz=execution['frequency_hz'],
        source_execution=audit['source_execution'],source_package=audit['source_package'],
        source_artifacts_rehashed=len(names),full_primary_audit_repeated=False,physical_projection_repeated=False,
        new_DATA_file=copied,old_DATA_semantic_sha256=data['sha256'],projection_output_rebound_only=True,
        native_calculation_performed=False,native_import_verified=False,training_certificate_transferred=False,
        calibration_confirmed=False,pipeline_run_manifest_created=False,scientific_verdict=None)
    write(prepared/'source-preparation-reuse.json',proof)
    for key in PRIOR_RECORDS:_bound(prior[key])
    return execution,audit['source_execution'],rebound


def _recheck_reused_preparation(q,prepared,source,api,kernel):
    """Rehash retained raw again after waiting for the original matrix owner."""
    from .native_pipeline_worker import _artifact_records
    prior=q['prior_preparation'];_prior_context(q,api,kernel)
    audit=load(_bound(prior['full_primary_audit']));projection=load(_bound(prior['physical_projection']))
    copied=file_record(prepared/'physical-model-DATA.json')
    proof_path=prepared/'source-preparation-reuse.json';proof=load(proof_path);terminal=load(prepared/'terminal.json')
    require(terminal.get('source_preparation_reused') is True and terminal.get('no_native_calculation') is True and
            terminal.get('source_preparation_reuse')==file_record(proof_path) and
            proof.get('kind')=='timelearner_windows_closed_frequency_preparation_reuse' and
            proof.get('schema_version')==1 and proof.get('prior_preparation')==prior and proof.get('new_DATA_file')==copied and
            all(proof.get(k) is False for k in ('full_primary_audit_repeated','physical_projection_repeated',
                'native_calculation_performed','native_import_verified','training_certificate_transferred',
                'calibration_confirmed','pipeline_run_manifest_created')),
            'closed_frequency_reuse_proof_changed_while_waiting')
    require(load(prepared/'full-primary-audit.json')==audit and
            all(copied[k]==prior['physical_data'][k] for k in ('sha256','size')) and
            load(prepared/'physical-projection.json')==dict(projection,output=copied) and
            audit['source_execution']==file_record(source/'native/execution.json') and
            audit['source_package']==file_record(Path(audit['source_package']['path'])),
            'closed_frequency_reused_preparation_changed_while_waiting')
    execution=load(source/'native/execution.json')
    _artifact_records(source/'native',execution)


def _pack(q, files, name):
    from .portable_primary import create_native_bundle
    from .external_archive import store
    root = _archive(q); staging = root/'staging'
    staging.mkdir(exist_ok=True)
    require(staging.resolve(strict=True) == staging and not staging.is_junction(),
            'closed_frequency_archive_staging_alias')
    expanded = sum(p.stat().st_size for p in files.values())
    require(len(files) <= 100000 and expanded <= q['maximum_primary_bytes'] and
            shutil.disk_usage(root).free >= 2*expanded+2*GIB,
            'closed_frequency_primary_pack_admission')
    destination = staging/(q['job_id']+'-'+name)
    packed = create_native_bundle(files, destination, dictionary_bytes=32*1024**2,
                                  deduplicate_content=True)
    return dict(members=len(packed['members']), expanded_bytes=packed['expanded_bytes'],
                objects={name:store(destination/name, root=root) for name in ('bundle.json', 'primary.tar.xz')},
                archive_root='/media/user/Data/Nmsdk-StructTrainExpArchive',
                original_source_unchanged=True, scientific_verdict=None)


def primary_worker(request):
    """Bounded full production audit and physical projection, never native Train."""
    from .native_pipeline_worker import audit_execution, _artifact_records
    from .physical_data_projection import project_file
    from .windows_stopped_recognition_study import _kernel, write
    from .process_runner import verify_runtime
    from .runtime import source_closure
    q, base, controls, binding = _context(request); api, kernel = _kernel()
    output = _closed_source(q, binding, api, kernel); native = output/'native'
    prepared = base/'jobs'/(q['job_id']+'-preparation')
    require(prepared.is_dir() and not any(prepared.iterdir()), 'closed_frequency_fresh_preparation')
    job = load(_bound(q['source_job'])); runtime = load(_bound(q['runtime_manifest']))
    verify_runtime(runtime)
    require(source_closure(Path(binding['sdk_source'])) == runtime['source_closure'],
            'closed_frequency_native_sdk_changed')
    if q['schema_version']==2:
        execution,execution_record,projection=_reuse_preparation(q,prepared,output,job,runtime,api,kernel)
    else:
        execution_record = file_record(native/'execution.json')
        audited = audit_execution('train', native, job)
        require('training_audit' in audited, 'closed_frequency_no_terminal_training_package')
        execution = load(native/'execution.json'); completed = audited['completed_boundary']
        require(type(completed) is bool and
                (completed or audited['training_outcome'] == 'budget_exhausted') and
                (not completed or audited['training_outcome'] in ('exact', 'search_unresolved')) and
                execution['model_revision'] == audited['training_audit']['model_revision'],
                'closed_frequency_unsupported_training_boundary')
        package = native/execution['package_path']; record = file_record(package)
        projection = project_file(package, prepared/'physical-model-DATA.json', expected_bytes=record['size'],
            expected_sha256=record['sha256'], maximum_source_bytes=4*GIB, maximum_output_bytes=128*1024**2)
        require(projection['model_revision'] == execution['model_revision'] and
                file_record(native/'execution.json') == execution_record, 'closed_frequency_projection_source_changed')
        write(prepared/'physical-projection.json', projection)
        write(prepared/'full-primary-audit.json', dict(full_primary_audit=audited,
            full_primary_audit_complete=True,
            source_execution=execution_record, source_package=record, source_native_owner=q['source_native_owner'],
            actual_process_result=file_record(output/'process-result.json'),
            original_case_closure=file_record(output.parent/(q['case_name']+'-closed.json')),
            training_outcome=audited['training_outcome'], completed_boundary=completed,
            process_and_named_group_closed=True, original_outcome_unchanged=True,
            pipeline_run_manifest_created=False, scientific_verdict=None))
    files = _files({'actual-training': output, 'frozen-declarations': Path(q['source_job']['path']).parent,
                    'preparation': prepared})
    files['adapter-declaration/request.json'] = Path(request)
    files['original-case-closure.json'] = output.parent/(q['case_name']+'-closed.json')
    for key in RECORDS: files['declaration/'+key+'.json'] = Path(q[key]['path'])
    if q['schema_version']==2:
        prior=q['prior_preparation']
        files.update(_files({'prior-adapter':Path(prior['request']['path']).parent,
                             'prior-preparation':Path(prior['physical_data']['path']).parent}))
        for key in PRIOR_RECORDS:files['prior-declaration/'+key+'.json']=_bound(prior[key])
    loaded = loaded_runtime_records(output/'process/loaded-files.json')
    for i, record in enumerate(loaded):
        path = _bound(record); files['actual-loaded-runtime/'+str(i).zfill(3)+'-'+path.name] = path
    write(prepared/'primary-archive.json', _pack(q, files, 'source-primary'))
    _artifact_records(native, execution)
    require(file_record(native/'execution.json') == execution_record, 'closed_frequency_source_changed_after_archive')
    if q['schema_version']==2:_prior_context(q,api,kernel)
    write(prepared/'terminal.json', dict(execution='completed', validity='valid',
        source_model_revision=projection['model_revision'], no_native_calculation=True,
        source_preparation_reused=q['schema_version']==2,
        source_preparation_reuse=None if q['schema_version']==1 else file_record(prepared/'source-preparation-reuse.json'),
        full_primary_audit_performed_here=q['schema_version']==1,physical_projection_performed_here=q['schema_version']==1,
        native_import_verified=False,training_certificate_transferred=False,calibration_confirmed=False,scientific_verdict=None))


def calibration_route(proposal, effective_threshold):
    """Keep valid negative calibration outcomes on the original recognition DATA."""
    from .native_evidence import number
    original = number(effective_threshold); status = proposal.get('status')
    reasons = {'candidate':'', 'nonseparable':'no_strictly_lower_foil_maximum',
               'unresolved':'midgap_not_representable'}
    require(type(status) is str and status in reasons and proposal.get('reason') == reasons[status],
            'closed_frequency_unknown_calibration_status')
    candidate = status == 'candidate'
    threshold = number(proposal.get('threshold')) if candidate else original
    require(candidate or proposal.get('threshold') is None,
            'closed_frequency_negative_calibration_has_candidate')
    return dict(calibration_status=status, calibration_reason=proposal['reason'],
                selected_threshold=threshold if candidate else None, effective_threshold=threshold,
                threshold_candidate_created=candidate, original_threshold_preserved=not candidate,
                calibration_confirmed=False, calibration_certificate_transferred=False)


def frozen_binding(confirmation, test, *, reference_phase='confirmation'):
    """Confirm a separate complete Test used the identical DATA and threshold."""
    left, right = confirmation['metrics'], test['metrics']
    require(reference_phase in ('baseline', 'confirmation') and
            confirmation['job']['run_id'] != test['job']['run_id'] and
            confirmation['model'] == test['model'] and
            confirmation['job']['trials'] != test['job']['trials'] and
            all(m['validity'] == 'valid' and m['data_only'] and len(m['trials']) == 8
                for m in (left, right)) and
            left['model_revision'] == right['model_revision'] == test['model']['model_revision'] and
            left['effective_threshold'] == right['effective_threshold'], 'closed_frequency_frozen_test_binding')
    strip = lambda job: [{k:v for k,v in r.items() if k not in ('run_id', 'trial_id')} for r in job['trials']]
    require(strip(confirmation['job']) == strip(test['job']), 'closed_frequency_frozen_test_protocol_changed')
    return dict(model_revision=right['model_revision'], physical_DATA_sha256=test['model']['sha256'],
                threshold=right['effective_threshold'], complete_observations=8,
                frozen_reference_phase=reference_phase,
                confirmation_counts=left['pooled_counts'] if reference_phase == 'confirmation' else None,
                frozen_reference_counts=left['pooled_counts'], Test_counts=right['pooled_counts'],
                protocol='historical_same_matrix', independent_evaluation=False,
                calibration_certificate_transferred=False, scientific_verdict=None)


def _run_native_sequence(q, base, controls, binding, prepared, *, guard, capacity):
    """Synchronous internal step for the Python process that owns a case queue.

    The caller must keep the queue stopped until this function returns. This is
    a Python composition API, not a JSON handoff or an alternate CLI. Public
    supervise still waits for the exact legacy matrix controller and predecessor.
    Source owner closure and completed production preparation are checked here.
    """
    from .windows_stopped_recognition_study import _kernel, live, write
    from .owned_python_job import _source_snapshot
    from .prepared_physical_export import prepare_conversion, prepare_threshold, run as edit_native
    from . import prepared_physical_evaluation as evaluation
    from .prepared_physical_repeat import _closed_evaluation
    from .physical_threshold_proposal import propose_physical_same_matrix_threshold
    from .physical_model_data_evidence import audit_physical_model_data
    validate_request(q); guard(); api, kernel = _kernel()
    source = _closed_source(q, binding, api, kernel)
    audit = load(prepared/'full-primary-audit.json')
    require(audit['full_primary_audit_complete'] is True and
            audit['source_execution'] == file_record(source/'native/execution.json') and
            audit['source_package'] == file_record(Path(audit['source_package']['path'])) and
            load(prepared/'terminal.json')['validity'] == 'valid',
            'closed_frequency_native_sequence_requires_actual_preparation')
    projection = load(prepared/'physical-projection.json')
    require(projection['source'] == audit['source_package'] and
            projection['output'] == file_record(prepared/'physical-model-DATA.json'),
            'closed_frequency_prepared_projection_changed')
    if q['schema_version']==2:_recheck_reused_preparation(q,prepared,source,api,kernel)
    outputs = {}
    source_job = load(Path(q['source_job']['path'])); stimulus = load(Path(q['stimulus_source']['path']))
    def edit(source, phase, threshold=None):
        guard(); capacity(10*GIB); name = q['job_id']+'-'+phase
        plan = dict(kind='timelearner_prepared_physical_'+('conversion' if threshold is None else 'threshold')+'_plan',
            schema_version=2, worker_root=str(base), source_data=file_record(source),
            runtime_manifest=file_record(controls/'native-runtime.json'), sdk_source=binding['sdk_source'],
            python_source=str(SOURCE), controls=str(base/'controls'/name), inputs=str(base/'jobs'/(name+'-inputs')),
            output=str(base/'jobs'/name), job_id=name)
        # Identity is the explicit native all-input recognition conversion:
        # preserve actual trained resistances/storage, without a supplied
        # amplitude-based normalization or historical branch N1 scaling. The
        # native DATA2 roundtrip audits the actual converted graph and record.
        if threshold is None: plan.update(conversion_spec=dict(schema_version=1, mode='identity', resistance_bounds=[]), reference_amplitudes=[])
        else: plan['threshold'] = threshold
        path = controls/(phase+'-plan.json'); write(path, plan)
        (prepare_conversion if threshold is None else prepare_threshold)(path)
        edit_native(Path(plan['controls']), cancel_file=controls/'cancel.request')
        output = Path(plan['output']); accepted = load(output/'terminal.json')
        require(accepted['native_process_completed'] and accepted['physical_roundtrip_verified'],
                'closed_frequency_native_edit_failed')
        owners = list(output.rglob('owned-process.json'))
        require(owners and all(not live(api, kernel, load(p)) and _group_closed(api, kernel, load(p))
                for p in owners), 'closed_frequency_native_edit_group_live')
        outputs[name] = output; outputs[name+'-controls'] = Path(plan['controls'])
        outputs[name+'-inputs'] = Path(plan['inputs'])
        return output/'native/model.json'
    def evaluate(source, phase):
        guard(); capacity(10*GIB); model = load(source)
        job = evaluation_job(q, source_job, model, stimulus, phase)
        plan = dict(kind='timelearner_prepared_physical_evaluation_plan', schema_version=3,
            worker_root=str(base), job_id=job['run_id'], source_data=file_record(source),
            runtime_manifest=file_record(controls/'native-runtime.json'), sdk_source=binding['sdk_source'],
            worker_origin=dict(root_commit=q['python_root'], path='Scripts/StructTrain/TimeLearner/prepared_physical_evaluation.py',
                sha256=file_record(Path(evaluation.__file__))['sha256']),
            job={k:v for k,v in job.items() if k not in ('source_model_data', 'sha256')},
            execution_limits=dict(memory_bytes=8*GIB, maximum_wall_seconds=q['native_evaluation_wall_seconds']))
        path = controls/(phase+'-plan.json'); write(path, plan); prepared_controls = evaluation.prepare(path)
        evaluation.run(prepared_controls, cancel_file=controls/'cancel.request')
        checked = _closed_evaluation(prepared_controls)
        outputs[job['run_id']] = checked['output']; outputs[job['run_id']+'-controls'] = prepared_controls
        outputs[job['run_id']+'-inputs'] = Path(checked['spec']['inputs'])
        return checked
    data = edit(prepared/'physical-model-DATA.json', 'conversion'); baseline = evaluate(data, 'baseline')
    proposal = propose_physical_same_matrix_threshold(baseline['output']/'native', baseline['job'], baseline['model'])
    write(controls/'threshold-proposal.json', proposal)
    route = calibration_route(proposal, baseline['metrics']['effective_threshold'])
    write(controls/'calibration-route.json', route)
    candidate = edit(data, 'threshold', route['selected_threshold']) if route['threshold_candidate_created'] else data
    frozen_record = file_record(candidate)
    audited = audit_physical_model_data(load(candidate), frozen=True)
    require(audited['effective_threshold'] == route['effective_threshold'], 'closed_frequency_candidate_threshold_changed')
    confirmation = evaluate(candidate, 'confirmation') if route['threshold_candidate_created'] else None
    test = evaluate(candidate, 'frozen-test')
    require(file_record(candidate) == frozen_record, 'closed_frequency_candidate_changed_after_freeze')
    measured = dict(frozen_binding(confirmation or baseline, test,
        reference_phase='confirmation' if confirmation is not None else 'baseline'), source_DATA_file=frozen_record)
    write(controls/'frozen-Test.json', measured)
    guard(); _source_snapshot(SOURCE, q['python_root'])
    # Include every derived native observation and process receipt; the
    # source archive remains a separate immutable object referenced here.
    outputs['preparation'] = prepared
    files = _files(outputs)
    for p in controls.iterdir():
        if p.is_file(): files['recognition-declaration/'+p.name] = p
    archive = _pack(q, files, 'recognition-primary'); write(controls/'recognition-archive.json', archive)
    source_audit = load(prepared/'full-primary-audit.json')
    write(controls/'terminal.json', dict(kind='timelearner_closed_frequency_actual_frozen_Test', schema_version=1,
        execution='completed', validity='valid', source_case=q['case_name'],
        source_Train_outcome=source_audit['training_outcome'],
        source_completed_boundary=source_audit['completed_boundary'],
        source_full_audit=file_record(prepared/'full-primary-audit.json'),
        source_primary=load(prepared/'primary-archive.json'), recognition_primary=archive,
        actual_confirmation_complete=confirmation is not None, frozen_Test_complete=True, **measured,
        baseline_counts=baseline['metrics']['pooled_counts'], calibration_status=route['calibration_status'],
        calibration_reason=route['calibration_reason'], selected_threshold=route['selected_threshold'],
        threshold_candidate_created=route['threshold_candidate_created'],
        original_threshold_preserved=route['original_threshold_preserved'],
        conversion_mode='identity', amplitude_normalization_applied=False,
        historical_branch_N1_scaling_applied=False,
        new_Train=False, training_certificate_transferred=False, calibration_confirmed=False))
    return load(controls/'terminal.json')


def supervise(request):
    from .windows_stopped_recognition_study import _kernel, live, write, state
    from .windows_process import execute
    from .native_gate import _environment
    from .runtime import runtime_content_identity, digest_json
    from .owned_python_job import _source_snapshot
    q, base, controls, binding = _context(request); api, kernel = _kernel()
    write(controls/'owner.json', dict(pid=os.getpid(), **api.identity(kernel.GetCurrentProcess())))
    started = time.monotonic(); request_record = file_record(Path(request))
    def guard():
        require(time.monotonic()-started < q['maximum_whole_seconds'] and
                not (controls/'cancel.request').exists(), 'closed_frequency_budget_or_cancel')
        require(file_record(Path(request)) == request_record, 'closed_frequency_request_changed')
        for key in RECORDS: _bound(q[key])
        if q['schema_version']==2:
            for key in PRIOR_RECORDS:_bound(q['prior_preparation'][key])
        if q['native_queue']['predecessor'] is not None:
            for record in q['native_queue']['predecessor'].values(): _bound(record)
        _archive(q)
    def capacity(minimum):
        begun = time.monotonic()
        while True:
            guard(); memory = api.Memory(); memory.length = ctypes.sizeof(memory)
            api.check(api.memory_status(ctypes.byref(memory)))
            if memory.available_physical >= minimum and shutil.disk_usage(base).free >= 32*GIB: return
            require(time.monotonic()-begun < q['maximum_wait_seconds'], 'closed_frequency_capacity_wait_budget')
            state(controls/'waiting.json', dict(phase='capacity', available_bytes=memory.available_physical)); time.sleep(15)
    def wait_for(role):
        begun = time.monotonic(); owner = load(Path(q[role]['path']))
        while True:
            guard()
            closed = not live(api, kernel, owner)
            if role == 'source_native_owner':
                closed = closed and _group_closed(api, kernel, owner)
                if closed:
                    case = Path(binding['output'])
                    ready = ((case/'process-result.json').is_file() and
                             (case.parent/(q['case_name']+'-closed.json')).is_file())
                    require(ready or live(api, kernel, load(Path(q['matrix_owner']['path']))),
                            'closed_frequency_source_exit_without_complete_receipt')
                    closed = ready
            if closed: return
            require(time.monotonic()-begun < q['maximum_wait_seconds'], 'closed_frequency_exact_owner_wait_budget')
            state(controls/'waiting.json', dict(phase=role, exact_owner=owner, native_Test_started=False)); time.sleep(15)
    try:
        wait_for('source_native_owner'); _closed_source(q, binding, api, kernel)
        original = load(Path(q['runtime_manifest']['path']))
        backend = file_record(SOURCE/'Scripts/StructTrain/TimeLearner/windows_process.py')
        require(backend['sha256'] == original['windows_backend']['sha256'], 'closed_frequency_backend_bytes_changed')
        runtime = deepcopy(original); runtime['windows_backend'] = backend
        runtime['runtime_identity'] = runtime_content_identity(runtime)
        runtime['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
        require(runtime['runtime_fingerprint'] == original['runtime_fingerprint'], 'closed_frequency_native_runtime_changed')
        write(controls/'native-runtime.json', runtime)
        prepared = base/'jobs'/(q['job_id']+'-preparation'); prepared.mkdir(exist_ok=False)
        helper = deepcopy(runtime)
        helper.update(executable=file_record(Path(sys.executable)), compiler=file_record(Path(sys.executable)),
            app_ini=request_record, resolved_libraries=[], loaded_process_files=None,
            build_flags=dict(runtime['build_flags'], role='closed_frequency_full_audit_projection_archive',
                             python_source_root=q['python_root']))
        helper['runtime_identity'] = runtime_content_identity(helper)
        helper['runtime_fingerprint'] = digest_json(helper['runtime_identity'])
        write(controls/'preparation-runtime.json', helper); capacity(18*GIB)
        with _environment(runtime['loader_environment']):
            result = execute(helper, ['-B', '-m', MODULE, '--primary-worker', str(request)], SOURCE,
                controls/'preparation-process', memory_bytes=16*GIB, maximum_processes=16,
                maximum_wall_seconds=q['preparation_wall_seconds'],
                lock_file=base/'locks'/(q['job_id']+'-preparation.lock'), cancel_file=controls/'cancel.request')
        write(controls/'preparation-process-result.json', result)
        require(result['execution'] == 'completed' and result['all_processes_closed'] and
                result['runtime_provenance'] == 'loaded_files_captured' and
                load(prepared/'terminal.json')['validity'] == 'valid', 'closed_frequency_full_preparation_failed')
        # The live coordinator owns the next Train's scheduling. Its current
        # nonblocking shared lock has no handoff; racing it can abort the queue.
        wait_for('matrix_owner')
        matrix_output = Path(load(Path(q['matrix_request']['path']))['output'])
        terminal_path = matrix_output/'terminal.json'; failure_path = matrix_output/'failure.json'
        require(terminal_path.is_file() != failure_path.is_file(), 'closed_frequency_matrix_exit_without_unique_receipt')
        if terminal_path.is_file():
            terminal = load(terminal_path)
            require(terminal['execution'] == 'completed' and terminal['all_owned_native_groups_closed'] is True and
                    {r['case'] for r in terminal['cases']} == set(CASES) and len(terminal['cases']) == 4,
                    'closed_frequency_matrix_terminal_changed')
        for p in matrix_output.rglob('owned-process.json'):
            owner = load(p)
            receipt = load(p.parent/'result.json')
            require(not live(api, kernel, owner) and _group_closed(api, kernel, owner),
                    'closed_frequency_matrix_native_group_live')
            require(receipt['all_processes_closed'] is True and receipt['job_name'] == owner['job_name'],
                    'closed_frequency_matrix_group_closure_receipt_missing')
        write(controls/'matrix-owner-closure.json', dict(exact_owner=q['matrix_owner'],
            source_receipt=file_record(terminal_path if terminal_path.is_file() else failure_path),
            source_controller_failed=failure_path.is_file(), all_observed_native_groups_closed=True,
            source_case_audit_independent_of_other_case_outcomes=True, scientific_verdict=None))
        previous = q['native_queue']['predecessor']
        if previous is not None:
            # This declared predecessor serializes separate case adapters using
            # the original shared native lock; no backend lock is bypassed.
            previous_q = load(Path(previous['request']['path'])); previous_owner = load(Path(previous['owner']['path']))
            while live(api, kernel, previous_owner):
                guard(); state(controls/'waiting.json', dict(phase='exact_native_followup_predecessor',
                    exact_owner=previous_owner, native_Test_started=False)); time.sleep(15)
            parent_controls = Path(previous['request']['path']).parent
            require((parent_controls/'terminal.json').is_file() or (parent_controls/'exception.json').is_file(),
                    'closed_frequency_predecessor_exit_without_receipt')
            previous_roots = [parent_controls, *list((base/'jobs').glob(previous_q['job_id']+'-*'))]
            for root in previous_roots:
                for p in root.rglob('owned-process.json'):
                    owner = load(p)
                    receipt = load(p.parent/'result.json')
                    require(not live(api, kernel, owner) and _group_closed(api, kernel, owner),
                            'closed_frequency_native_predecessor_group_live')
                    require(receipt['all_processes_closed'] is True and receipt['job_name'] == owner['job_name'],
                            'closed_frequency_predecessor_group_closure_receipt_missing')
        _run_native_sequence(q, base, controls, binding, prepared, guard=guard, capacity=capacity)
    except BaseException as error:
        write(controls/'exception.json', dict(reason=str(error), traceback=traceback.format_exc(),
            no_automatic_Train_or_native_retry=True, scientific_verdict=None)); raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--supervise', type=Path); group.add_argument('--primary-worker', type=Path)
    args = parser.parse_args()
    (supervise if args.supervise else primary_worker)(args.supervise or args.primary_worker)
