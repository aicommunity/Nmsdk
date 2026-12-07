"""Run six admitted stock Gen/PSI cases through real Train and frozen Test.

Linux only. The caller owns a bounded Python unit and immutable SDK/runtime.
Every native call uses an existing production runner. No live queue is attached,
no automatic retry is performed, and physical DATA transfers no certificate.
"""
import argparse
from copy import deepcopy
import gc
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import threading
import time
import traceback

sys.dont_write_bytecode = True
from .native_evidence import load, load_json, number, require
from .runtime import file_record
from .stock_gen_psi_matrix import CASE_IDS, TOPOLOGIES, PROFILE_FAMILY_INTERVENTION

SOURCE = Path(__file__).resolve().parents[3]
GIB = 1024**3
DATA_ID = '53aa6baa-14da-4688-b16c-7bbd52b8dae3'
BASES = ('/home/user/timelearner-refactor', '/media/user/Data/TimeLearnerRefactor', '/home/user/Nmsdk-experiments')
LIMITS = {'preflight_wall_seconds', 'control_wall_seconds', 'train_wall_seconds', 'evaluation_wall_seconds',
          'postprocessing_wall_seconds', 'archive_wall_seconds',
          'maximum_whole_seconds', 'capacity_wait_seconds', 'native_memory_bytes', 'native_tasks',
          'controller_memory_bytes', 'controller_tasks', 'maximum_stage_bytes', 'maximum_total_data_bytes',
          'maximum_root_new_bytes', 'maximum_archive_new_bytes', 'minimum_root_free_bytes',
          'minimum_data_free_bytes', 'archive_min_free_bytes'}
FIELDS = {'kind', 'schema_version', 'job_id', 'matrix_id', 'actor_commit', 'python_source', 'execution_root', 'sdk_source',
          'runtime_manifest', 'runtime_fingerprint', 'source_jobs', 'profile_family_intervention',
          'patterns', 'case_order', 'resource_registry', 'resource_policy', 'volume_registry', 'root_volume_registry',
          'data_root', 'data_marker', 'controller_directory', 'gate_directory', 'gate_inputs', 'limits',
          'case_subset', 'shared_admission', 'prior_batches', 'archive_root', 'archive_marker'}
FIELDS.add('operation')
RECORD_ROLES = ('runtime_manifest', 'patterns', 'data_marker', 'archive_marker')
GATE_FILES = {'specification.json', 'runtime.json', 'native.xml', 'result.json'}
CONTINUOUS_CONTROLLER = 'whole_controller_pool_v2'


def controller_covered(q):
    """Opt-in ownership policy; legacy immutable requests keep their semantics."""
    return q['resource_policy'] == CONTINUOUS_CONTROLLER


def stage_demands(q, *, edit=False):
    limits=q['limits']
    memory=9*GIB if edit else limits['native_memory_bytes']+(
        0 if controller_covered(q) else limits['controller_memory_bytes'])
    return dict(slots=1,memory_bytes=memory,disk_bytes=(256 if edit else 128)*1024**2)


def _hex(value, n):
    return type(value) is str and re.fullmatch('[0-9a-f]{'+str(n)+'}', value) is not None


def _path(value):
    return (type(value) is str and '\x00' not in value and '\\' not in value and
            PurePosixPath(value).is_absolute() and not value.startswith('//') and
            value==str(PurePosixPath(value)) and '..' not in PurePosixPath(value).parts and value != '/')


def _record(row):
    return (type(row) is dict and set(row) == {'path','size','sha256'} and _path(row['path']) and
            type(row['size']) is int and 0 < row['size'] <= 4*GIB and _hex(row['sha256'],64))


def validate_request(q):
    """Closed request declaration only; no filesystem or native execution."""
    require(type(q) is dict and set(q) in (FIELDS,FIELDS-{'case_subset'}) and q['kind'] == 'timelearner_stock_gen_psi_coordinator' and
            type(q['schema_version']) is int and q['schema_version'] == 1, 'stock_psi_coordinator_schema')
    require(all(type(q[k]) is str and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{1,47}',q[k]) for k in ('job_id','matrix_id')) and
            _hex(q['actor_commit'],40) and _hex(q['runtime_fingerprint'],64), 'stock_psi_coordinator_identity')
    require(q['execution_root'] in BASES and q['data_root'] == '/mnt/disk2tb/Nmsdk-StructTrainExpData' and
            all(_path(q[k]) for k in ('python_source','sdk_source','resource_registry','volume_registry','root_volume_registry',
                                      'controller_directory','gate_directory','archive_root')), 'stock_psi_coordinator_paths')
    base = PurePosixPath(q['execution_root'])
    resource_registry = PurePosixPath(q['resource_registry'])
    require(resource_registry.parent == base and
            re.fullmatch(r'resource-reservations(?:-[A-Za-z0-9_-]+)?\.sqlite3',resource_registry.name) is not None and
            q['resource_policy'] in ('existing_pool_v2',CONTINUOUS_CONTROLLER) and
            q['profile_family_intervention'] == PROFILE_FAMILY_INTERVENTION and
            type(q['case_order']) is list and q['case_order'] == list(CASE_IDS),
            'stock_psi_coordinator_fixed_matrix')
    require(q['operation'] in ('admission','cases') and
            ((q['operation']=='admission' and q['shared_admission'] is None and not q['prior_batches'] and
              q.get('case_subset') is None) or
             (q['operation']=='cases' and q['shared_admission'] is not None and q['prior_batches'])),
            'stock_psi_separate_admission_and_case_attempts')
    require(not controller_covered(q) or q['operation']=='cases',
            'stock_psi_continuous_controller_cases_only')
    subset=q.get('case_subset')
    require(subset is None or type(subset) is list and 1<=len(subset)<=6 and all(type(v) is str for v in subset) and
            len(set(subset))==len(subset) and all(v in CASE_IDS for v in subset) and
            subset==[v for v in CASE_IDS if v in subset], 'stock_psi_explicit_case_subset')
    require((q['shared_admission'] is None or _record(q['shared_admission'])) and
            type(q['prior_batches']) is list and all(_record(r) for r in q['prior_batches']) and
            (q['shared_admission'] is not None or not q['prior_batches']) and
            PurePosixPath(q['volume_registry']).parent==base and
            PurePosixPath(q['root_volume_registry']).parent==base and
            len({q[k] for k in ('volume_registry','root_volume_registry','resource_registry')})==3,
            'stock_psi_batch_reuse_records')
    require(all(_record(q[k]) for k in RECORD_ROLES) and
            PurePosixPath(q['data_marker']['path']) == PurePosixPath(q['data_root'])/'data.root.json' and
            PurePosixPath(q['archive_marker']['path']) == PurePosixPath(q['archive_root'])/'archive.root.json' and
            type(q['source_jobs']) is dict and set(q['source_jobs']) == set(TOPOLOGIES) and
            all(_record(r) for r in q['source_jobs'].values()), 'stock_psi_coordinator_bound_inputs')
    gates = q['gate_inputs']
    require(type(gates) is dict and set(gates) == GATE_FILES and all(_record(r) for r in gates.values()) and
            all(PurePosixPath(r['path']) == PurePosixPath(q['gate_directory'])/name for name,r in gates.items()),
            'stock_psi_coordinator_gate_inputs')
    records = [q[k] for k in RECORD_ROLES]+list(q['source_jobs'].values())+list(gates.values())+q['prior_batches']+(
        [q['shared_admission']] if q['shared_admission'] is not None else [])
    require(len({r['path'] for r in records}) == len(records), 'stock_psi_coordinator_duplicate_input_role')
    limits=q['limits']
    require(type(limits) is dict and set(limits) == LIMITS and all(type(v) is int and v>0 for v in limits.values()),
            'stock_psi_coordinator_integer_limits')
    require(1 <= limits['preflight_wall_seconds'] <= 900 and 1 <= limits['control_wall_seconds'] <= 900 and
            39600 <= limits['train_wall_seconds'] <= 43200 and 1 <= limits['evaluation_wall_seconds'] <= 36000 and
            limits['capacity_wait_seconds'] <= 172800 and
            limits['postprocessing_wall_seconds']<=21600 and limits['archive_wall_seconds']<=14400 and
            (1 if q['operation']=='admission' else 16)*GIB <= limits['controller_memory_bytes'] <= 48*GIB and
            limits['native_memory_bytes'] == 8*GIB and 64 <= limits['native_tasks'] <= 128 and
            16 <= limits['controller_tasks'] <= 256 and limits['maximum_stage_bytes'] <= 4*GIB and
            limits['maximum_total_data_bytes'] >= limits['maximum_stage_bytes'] and
            (128*1024**2 if q['operation']=='admission' else 4*GIB) <= limits['maximum_root_new_bytes'] <= 32*GIB and
            limits['minimum_root_free_bytes'] >= (16 if q['execution_root']=='/media/user/Data/TimeLearnerRefactor' else 32)*GIB and
            min(limits['minimum_data_free_bytes'],limits['archive_min_free_bytes']) >= 16*GIB,
            'stock_psi_coordinator_limit_contract')
    population=0 if q['operation']=='admission' else len(subset) if subset is not None else 1
    admission=6*limits['preflight_wall_seconds']+48*limits['control_wall_seconds'] if q['operation']=='admission' else 0
    minimum = admission+population*(limits['train_wall_seconds']+3*limits['evaluation_wall_seconds']+7200)+(
        limits['postprocessing_wall_seconds']+limits['archive_wall_seconds']+limits['capacity_wait_seconds'])
    require(minimum <= limits['maximum_whole_seconds'] <= 86400,
            'stock_psi_coordinator_whole_budget')
    return q


def validate_patterns(rows, target):
    """The request carries eight identified historical Same-Matrix patterns."""
    from .model_identity import canonical_model_sha256 as sha
    require(type(rows) is list and len(rows)==8 and all(type(r) is dict and
            set(r)=={'sample_id','label','pattern_hash','pattern_isi'} and
            type(r['sample_id']) is str and r['sample_id'] and r['label'] in ('target','foil') and
            type(r['pattern_isi']) is list and len(r['pattern_isi'])==4 and
            all(number(v)>=0 for v in r['pattern_isi']) and sum(r['pattern_isi'])<2. and
            r['pattern_hash']==sha(r['pattern_isi']) for r in rows), 'stock_psi_eight_pattern_contract')
    require(len({r['sample_id'] for r in rows})==len({r['pattern_hash'] for r in rows})==8 and
            [r['pattern_isi'] for r in rows if r['label']=='target']==[target] and
            all((r['pattern_isi']==target)==(r['label']=='target') for r in rows), 'stock_psi_pattern_target_binding')
    return rows


def load_bound_patterns(record, target):
    """Read the hash-bound eight-pattern JSON array through the strict reader."""
    return validate_patterns(load_json(_bound(record)), target)


def eligible_training(execution, audited):
    """Budget/unresolved diagnostics are eligible; malformed/invalid Train is not."""
    require(type(execution.get('completed_boundary')) is bool and
            audited.get('completed_boundary') is execution['completed_boundary'] and
            audited.get('training_outcome')==execution.get('training_outcome') and
            type(audited.get('training_audit')) is dict and
            _hex(execution.get('model_revision'),64) and
            audited['training_audit'].get('model_revision')==execution['model_revision'],
            'stock_psi_full_training_audit_required')
    tick_stop=(execution['execution']=='model_tick_budget_exhausted' and
               execution['training_outcome']=='external_stop' and execution['completed_boundary'] is False)
    require(execution['execution'] in ('completed','model_tick_budget_exhausted') and
            (execution['training_outcome'] in ('exact','search_unresolved','budget_exhausted') or tick_stop),
            'stock_psi_invalid_or_interrupted_Train_has_no_transfer')
    require(execution['package_path'] == ('train_learned_state.json' if execution['completed_boundary'] else
                                          'train_stopped_state.json'), 'stock_psi_actual_training_package')
    return dict(source_Train_outcome=execution['training_outcome'],
                source_native_execution_status=execution['execution'],
                source_completed_boundary=execution['completed_boundary'], training_certificate_transferred=False)


def evaluation_job(case_id, source_job, model, patterns, phase, *, attempt_id):
    from .model_identity import canonical_model_sha256 as sha
    from .physical_model_data_evidence import audit_physical_model_data
    from .physical_threshold_proposal import CRITERION
    from .native_pipeline_worker import validate_job
    require(case_id in CASE_IDS and phase in ('baseline','confirmation','frozen-test'), 'stock_psi_evaluation_phase')
    audit_physical_model_data(model,frozen=True)
    target=source_job['configuration']['model']['initial_isi']; validate_patterns(patterns,target)
    require(model['configuration']['model']['initial_isi']==target and
            model['configuration']['model']['frequency_hz']==2000 and
            model['configuration']['model']['branch'] is source_job['configuration']['model']['branch'],
            'stock_psi_evaluation_actual_model_binding')
    name=attempt_id+'/'+case_id+'/'+phase
    trials=[dict(row,run_id=name,trial_id=name+'/trial-'+str(i),duration=2.,maximum_samples=4005,
                 reset_policy='reset_per_trial',record_threshold_potential=True) for i,row in enumerate(patterns)]
    job=dict(kind='timelearner_native_physical_model_evaluation_job',schema_version=1,
        owner_class=source_job['owner_class'],implementation_id=model['implementation_id'],maximum_model_ticks=32032,
        run_id=name,coverage_policy='per_trial_windows',criterion=deepcopy(CRITERION),trials=trials,source_model_data=model)
    job['sha256']=sha(job); validate_job('physical-model-evaluate',job,(model,))
    return job


def case_stages(threshold_status):
    """Scheduling declaration; no stage receipt or numerical success is invented."""
    require(threshold_status in ('candidate','nonseparable','unresolved'), 'stock_psi_threshold_status')
    return ('train','full-audit','physical-DATA','conversion','baseline','threshold-proposal')+(
        ('threshold-candidate','confirmation') if threshold_status=='candidate' else ())+('frozen-test',)


def serial_cases(case_order, execute_case, closed):
    """The next callback is unreachable until the prior case's groups are closed."""
    require(type(case_order) in (list,tuple) and case_order and len(set(case_order))==len(case_order) and
            list(case_order)==[v for v in CASE_IDS if v in case_order],'stock_psi_serial_case_order')
    rows=[]
    for name in case_order:
        row=execute_case(name)
        require(type(row) is dict and row.get('case')==name and
                row.get('status') in ('case_completed','case_invalid','operational_preparation_error') and
                type(row.get('case_attempted')) is bool and
                row['case_attempted'] is (row['status']!='operational_preparation_error'), 'stock_psi_case_receipt')
        require(closed(name) is True,'stock_psi_case_group_not_closed')
        rows.append(row)
        if not row['case_attempted'] or row.get('stop_party') is True:break
    return rows


def batch_cases(q, prior_rows):
    """No implicit retry of a completed or failed prior Train."""
    require(type(prior_rows) is list and all(type(r) is dict and r.get('case') in CASE_IDS and
            r.get('status') in ('case_completed','case_invalid','operational_preparation_error') and
            type(r.get('case_attempted')) is bool and
            r['case_attempted'] is (r['status']!='operational_preparation_error') for r in prior_rows), 'stock_psi_prior_case_rows')
    seen=[r['case'] for r in prior_rows if r['case_attempted']]
    require(len(seen)==len(set(seen)),'stock_psi_prior_case_duplicate')
    remaining=[v for v in CASE_IDS if v not in seen]
    subset=q.get('case_subset')
    selected=remaining[:1] if subset is None else list(subset)
    require(selected and all(v in remaining for v in selected),'stock_psi_case_already_attempted_or_none_left')
    return selected,remaining


def whole_volume_demand(maximum_total_bytes, capacity):
    require(type(maximum_total_bytes) is int and 0<maximum_total_bytes<=capacity['disk_bytes'],
            'stock_psi_whole_volume_quantity_capacity_too_small')
    return dict(disk_bytes=maximum_total_bytes)


def root_output_roots(q):
    """All private root writes, including both production edit phases, upfront."""
    base=Path(q['execution_root']);roots=[base/'readbacks'/q['job_id']]
    for index in range(len(CASE_IDS)):
        for phase in ('conversion','threshold'):
            name=q['job_id']+'-'+str(index)+'-'+phase
            roots.extend((base/'requests'/name,base/'readbacks'/(name+'-inputs'),base/'readbacks'/name))
    return roots


def root_volume_demand(maximum_root_bytes,primary_capacity,root_capacity):
    require(type(root_capacity) is dict and set(root_capacity)=={'disk_bytes'} and
            0<root_capacity['disk_bytes']<=primary_capacity['disk_bytes'] and
            type(maximum_root_bytes) is int and 0<maximum_root_bytes<=root_capacity['disk_bytes'],
            'stock_psi_root_quantity_capacity_too_small')
    return dict(disk_bytes=maximum_root_bytes)


def root_admission_bytes(limits,root_capacity,primary_reserved_bytes,*,archive_same_device=False):
    # Back the entire persistent ledger plus actual concurrent primary claims
    # and this producer's largest transient phase (legacy export256MiB).
    return (limits['minimum_root_free_bytes']+root_capacity['disk_bytes']+primary_reserved_bytes+256*1024**2+
            (limits['maximum_archive_new_bytes'] if archive_same_device else 0))


def root_handoff_note(reference):
    note=json.dumps(dict(kind='stock_psi_root_handoff',schema_version=1,catalogue_archive_reference=reference),
                    sort_keys=True,separators=(',',':'),allow_nan=False)
    require(len(note)<=1024,'stock_psi_root_release_note_budget')
    return note


def _archive_files(roots):
    files={}
    for role,root in roots.items():
        for path in sorted(root.rglob('*')):
            if path.is_symlink():
                target=path.resolve(strict=True)
                require(path.name in {'NeuroModeler.'+v for v in ('INFO','WARNING','ERROR','FATAL')} and
                        target.is_file() and not target.is_symlink() and target.parent==path.parent and
                        '.log.'+path.name.split('.')[-1]+'.' in target.name,'stock_psi_archive_alias')
                alias='retain-regular-glog-aliases-v1'
            elif path.is_file():target=path;alias=None
            else:continue
            files[role+'/'+path.relative_to(root).as_posix()]=dict(path=path,target=target,alias=alias)
    return files


def archive_capacity_required(limits, published_bytes=0):
    """Conservative admission only, without claiming a shared NAS reservation."""
    require(type(published_bytes) is int and 0<=published_bytes<=limits['maximum_archive_new_bytes'],
            'stock_psi_archive_output_ceiling')
    return limits['archive_min_free_bytes']+limits['maximum_archive_new_bytes']-published_bytes


def _resident_bytes():
    return int(next(v.split()[1] for v in Path('/proc/self/status').read_text().splitlines()
                    if v.startswith('VmRSS:')))*1024


def native_resources(*,actor,sdk,controls,metadata,runtime_directory,data_directory,source=None):
    """Only local metadata is writable in the primary pool; Data2 is a reader."""
    from .resource_reservations import coalesce_resource_requests
    rows=[dict(path=str(p),access=a) for p,a in ((actor,'read'),(sdk,'read'),(controls,'read'),
          (metadata,'write'),(runtime_directory,'read'),(data_directory,'read'))]
    if source is not None:rows.append(dict(path=str(Path(source).parent),access='read'))
    return coalesce_resource_requests(rows)


def _matrix_input(q):
    from .model_identity import canonical_model_sha256 as sha
    keys=('matrix_id','actor_commit','python_source','sdk_source','runtime_manifest','runtime_fingerprint',
          'source_jobs','profile_family_intervention','patterns','case_order','data_root','data_marker')
    return sha({**{k:q[k] for k in keys},'execution_limits':{k:q['limits'][k] for k in
        ('train_wall_seconds','evaluation_wall_seconds','native_memory_bytes','native_tasks')}})


def _write(path,value):
    from .native_calibration_worker import _write as write
    write(Path(path),value)


def _bound(row):
    path=Path(row['path'])
    require(path.resolve(strict=True)==path and all(not p.is_symlink() for p in (path,*path.parents)) and
            file_record(path)==row,'stock_psi_bound_input_changed')
    return path


def _mount_type(path):
    path=Path(path);matches=[]
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        fields=line.split();separator=fields.index('-')
        mount=Path(re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),fields[4]))
        if path.is_relative_to(mount):matches.append((len(mount.parts),fields[separator+1]))
    require(matches,'stock_psi_filesystem_type_unknown')
    return max(matches)[1]


def _condition(job, initial, runtime, patterns, intervention, limits):
    from .condition import CONDITION_ROLES, ConditionSpec, artifact
    from .physical_threshold_proposal import RULE, CRITERION
    from .runtime import runtime_content_identity
    c=deepcopy(job['configuration']);c.pop('run_id')
    payloads=dict(algorithm=dict(id='native-stock-gen-psi-matrix-v1',
        code={k:v['head'] for k,v in runtime['source_closure'].items()},
        native_runtime_content=runtime_content_identity(runtime)),
        model_spec=c['model'],storage_profiles=dict(stock_class=c['model']['neuron_class'],effective_model=initial['model']),
        initial_state=dict(cold=True,model_revision=initial['sha256']),training_plan=c,
        input_data=dict(training_isi=c['model']['initial_isi'],patterns=patterns),
        presentation_protocol=dict(training={k:c[k] for k in ('duration','windows','stimulus_profile','peak_selection')},
                                   Test_duration=2.,reset_policy='reset_per_trial'),
        calibration_spec=dict(protocol='historical_same_matrix',rule=RULE,actual_confirmation_required=True),
        evaluation_spec=dict(patterns=patterns,criterion=CRITERION,independent_evaluation=False),
        execution_policy=dict(maximum_model_ticks=job['maximum_model_ticks'],maximum_wall_seconds=c['maximum_wall_seconds'],
            profile_family_intervention=intervention, native_train_wall_seconds=limits['train_wall_seconds'],
            native_evaluation_wall_seconds=limits['evaluation_wall_seconds'],native_memory_bytes=limits['native_memory_bytes'],
            native_tasks=limits['native_tasks']),
        randomness_spec=dict(declared_random_factors=[],cold_runs_per_condition=1))
    artifacts={role:artifact(role,payloads[role]) for role in CONDITION_ROLES}
    condition=ConditionSpec(controller_version=2,amplitude_goal='captured_per_input',
                            **{role:a['sha256'] for role,a in artifacts.items()})
    condition.resolve({a['sha256']:a for a in artifacts.values()})
    return dict(condition=condition.to_object(),condition_fingerprint=condition.fingerprint,artifacts=artifacts,
                native_execution_verified=False,scientific_verdict=None)

class Coordinator:
    def __init__(self,request):
        self.created_output=False;self.ready_for_run=False;self.root_release_started=False
        require(sys.platform=='linux' and __debug__,'stock_psi_linux_assertions_required')
        self.request=Path(request).resolve(strict=True);self.q=validate_request(load(self.request));q=self.q
        self.base=Path(q['execution_root']);self.sdk=Path(q['sdk_source']);self.data=Path(q['data_root'])
        self.controls=self.request.parent;self.metadata=self.base/'readbacks'/q['job_id']
        self.output=self.data/'experiments/timelearner'/q['job_id'];self.started=time.monotonic()
        require(self.request==self.base/'requests'/q['job_id']/'request.json' and
                self.base.resolve(strict=True)==self.base and SOURCE==Path(q['python_source']).resolve(strict=True) and
                self.sdk.resolve(strict=True)==self.sdk and not self.metadata.exists() and not self.output.exists(),
                'stock_psi_fresh_owned_paths')
        require(all(not root.is_relative_to(code) and not code.is_relative_to(root)
                    for root in (self.metadata,self.output) for code in (SOURCE,self.sdk)),
                'stock_psi_outputs_overlap_code')
        require(all(p.is_dir() and p.resolve(strict=True)==p for p in (self.metadata.parent,self.output.parent)),
                'stock_psi_external_parent_missing_or_alias')
        self.records=[q[k] for k in RECORD_ROLES]+list(q['source_jobs'].values())+list(q['gate_inputs'].values())
        self.records+=q['prior_batches']+([q['shared_admission']] if q['shared_admission'] is not None else [])
        for row in self.records:_bound(row)
        marker=load(_bound(q['data_marker']))
        require(marker['storage_id']==DATA_ID and marker['not_an_archive_root_alias'] is True and
                self.data.resolve(strict=True)==self.data,'stock_psi_data_storage_marker')
        from .owned_python_job import _source_snapshot
        from .process_runner import verify_runtime
        from .runtime import source_closure
        from .contained_process import inspect
        self.actor_before=_source_snapshot(SOURCE,q['actor_commit'])
        self.runtime=load(_bound(q['runtime_manifest']));verify_runtime(self.runtime)
        require(self.runtime['runtime_fingerprint']==q['runtime_fingerprint'] and
                source_closure(self.sdk)==self.runtime['source_closure'],'stock_psi_runtime_source_changed')
        state=inspect(Path(q['controller_directory']))
        require(not state['all_processes_closed'] and state['binding']['initial_main_pid']==os.getpid() and
                state['memory_max']==q['limits']['controller_memory_bytes'] and
                state['tasks_max']==q['limits']['controller_tasks'],'stock_psi_bounded_controller_required')
        controller_request=load(Path(q['controller_directory'])/'request.json')
        age=time.monotonic()-int(Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19])/os.sysconf('SC_CLK_TCK')
        require(1<=controller_request['maximum_wall_seconds']<=86400 and
                controller_request['maximum_wall_seconds']-age>=q['limits']['maximum_whole_seconds']+60,
                'stock_psi_controller_lifetime_insufficient')
        from .resource_reservations import Reservations
        self.registry=Reservations.open_existing(Path(q['resource_registry']))
        # prepared_physical_export.run currently owns a schema2 quantity lease;
        # it cannot consume a managed-family schema3 pool without API changes.
        require(self.registry.managed_units is False and self.registry.capacity is not None and
                not self.registry.disk_only,
                'stock_psi_resource_policy_changed')
        self.volume=Reservations.open_existing(Path(q['volume_registry']))
        require(self.volume.disk_root==self.data and self.volume.path.parent==self.base and
                self.volume.path.resolve(strict=True)==self.volume.path and
                self.volume.path.stat().st_dev==self.base.stat().st_dev and
                _mount_type(self.volume.path)=='ext4','stock_psi_volume_registry_root')
        volume_demand=whole_volume_demand(q['limits']['maximum_total_data_bytes'],self.volume.capacity)
        self.root_volume=Reservations.open_existing(Path(q['root_volume_registry']))
        require(self.root_volume.disk_only and self.root_volume.disk_root==self.base and
                self.root_volume.path.parent==self.base and self.root_volume.path.resolve(strict=True)==self.root_volume.path and
                self.root_volume.path.stat().st_dev==self.base.stat().st_dev and
                _mount_type(self.root_volume.path)=='ext4','stock_psi_root_registry_policy')
        root_demand=root_volume_demand(q['limits']['maximum_root_new_bytes'],self.registry.capacity,self.root_volume.capacity)
        self.metadata_roots=root_output_roots(q)
        require(all(not p.exists() and p.parent.is_dir() and p.parent.resolve(strict=True)==p.parent and
                    not any(p.is_relative_to(code) or code.is_relative_to(p) for code in (SOURCE,self.sdk))
                    for p in self.metadata_roots),'stock_psi_root_output_scopes_not_fresh')
        from .external_archive import _root
        self.archive=_root(q['archive_root'])
        require(self.archive==Path(q['archive_root']),'stock_psi_archive_root_alias')
        self.archive_published_bytes=0;self.archive_inflight_bytes=0;self.archive_references={};self.archive_started=None
        self.phase_deadline=None;self.postprocessing_elapsed=0.;self.postprocessing_started=None
        self.postprocessing_pending=None
        primary_reserved=self.registry.inspect()['reserved']['disk_bytes']
        require(shutil.disk_usage(self.base).free>=root_admission_bytes(q['limits'],self.root_volume.capacity,primary_reserved,
                    archive_same_device=self.archive.stat().st_dev==self.base.stat().st_dev) and
                shutil.disk_usage(self.data).free>=q['limits']['minimum_data_free_bytes']+q['limits']['maximum_total_data_bytes'],
                'stock_psi_whole_disk_admission')
        require(shutil.disk_usage(self.archive).free>=archive_capacity_required(q['limits']),
                'stock_psi_archive_capacity_admission')
        self.native_roots=[];self.edit_roots=[];self.waited_seconds=0.
        self.leases=[];self.retained_primary_leases=[];self.active=None;self.errors=[]
        self.stop_event=threading.Event();self.mutex=threading.RLock();self.request_record=file_record(self.request)
        self.controller_lease=None
        if controller_covered(q):
            # The Python allocator may retain the audited full history. Cover
            # this owner once for its entire lifetime, not once per native call.
            require(self.registry.capacity['slots']>=2 and
                    self.registry.capacity['memory_bytes']>=q['limits']['controller_memory_bytes']+9*GIB,
                    'stock_psi_controller_and_edit_quantity_capacity_too_small')
            self.controller_lease=self.registry.reserve(q['job_id']+'-controller',
                [dict(path=str(SOURCE),access='read'),dict(path=str(self.controls),access='read'),
                 dict(path=str(self.base/'stock-gen-psi-controller-lane'),access='write')],
                ttl_seconds=600,demands=dict(slots=1,memory_bytes=q['limits']['controller_memory_bytes'],disk_bytes=0))
            self.leases.append((self.registry,self.controller_lease))
            self.retained_primary_leases.append(self.controller_lease['token'])
        # Schema4 reserves actual persistent bytes before the first private
        # root directory/file. No second root write lease is taken per stage.
        try:
            self.root_lease=self.root_volume.reserve(q['job_id']+'-root',
                [dict(path=str(p),access='write') for p in self.metadata_roots],ttl_seconds=600,demands=root_demand)
        except BaseException:
            if self.controller_lease is not None:
                self.registry.release(self.controller_lease['token'],
                    note='Root admission refused before private output, history loading or any native call.')
            raise
        self.leases.append((self.root_volume,self.root_lease))
        self.metadata.mkdir();self.created_output=True;self.output.mkdir()
        _write(self.metadata/'whole-root-reservation.json',self.root_lease)
        if self.controller_lease is not None:
            _write(self.metadata/'whole-controller-reservation.json',dict(lease=self.controller_lease,
                release_policy='external_recovery_after_exact_controller_and_all_children_close',
                native_and_edit_quantities_reserved_separately=True,scientific_verdict=None))
        _write(self.metadata/'owner.json',dict(pid=os.getpid(),controller_directory=q['controller_directory'],
            controller_binding=state['binding'],request=self.request_record))
        self._admission_gate()
        from .stock_gen_psi_matrix import declare_matrix
        raw={k:_bound(v).read_bytes() for k,v in q['source_jobs'].items()}
        self.jobs,self.declaration=declare_matrix(raw,q['matrix_id'],
            profile_family_intervention=q['profile_family_intervention'],
            expected_source_file_sha256={k:v['sha256'] for k,v in q['source_jobs'].items()})
        self.patterns=load_bound_patterns(q['patterns'],
            self.jobs[CASE_IDS[0]]['configuration']['model']['initial_isi'])
        self.job_paths={}
        for name,job in self.jobs.items():
            path=self.metadata/(name+'.json');_write(path,job);self.job_paths[name]=path
        _write(self.metadata/'declaration.json',self.declaration);_write(self.metadata/'request.json',q)
        self.matrix_input_sha256=_matrix_input(q)
        self.prior_rows=self._prior_batches()
        self.selected,self.unexecuted_before=([],list(CASE_IDS)) if q['operation']=='admission' else batch_cases(q,self.prior_rows)
        self.volume_lease=self.volume.reserve(q['job_id'],[dict(path=str(self.output),access='write')],
            ttl_seconds=600,demands=volume_demand)
        self.leases.append((self.volume,self.volume_lease))
        _write(self.metadata/'whole-volume-reservation.json',self.volume_lease)
        _write(self.metadata/'batch-plan.json',dict(full_case_registry=list(CASE_IDS),case_subset=self.selected,
            previously_attempted=[r['case'] for r in self.prior_rows if r['case_attempted']],unexecuted_before=self.unexecuted_before,
            matrix_input_sha256=self.matrix_input_sha256,maximum_whole_seconds=q['limits']['maximum_whole_seconds'],
            archive_capacity_admitted=True,archive_shared_quantity_reserved=False,
            archive_multiwriter_ledger_implemented=False,archive_compression_applied=False,
            archive_maximum_new_bytes=q['limits']['maximum_archive_new_bytes'],
            whole_root_reserved_bytes=root_demand['disk_bytes'],root_quantity_registry=str(self.root_volume.path),
            root_quantity_token=self.root_lease['token']))
        self.monitor=threading.Thread(target=self._watch,daemon=True);self.monitor.start()
        self.ready_for_run=True

    def _admission_gate(self):
        from .native_gate import supported_specification,audit_junit
        from .native_process_policy import audit_contained_attempt
        root=Path(self.q['gate_directory']);spec=load(root/'specification.json');runtime=load(root/'runtime.json')
        result=load(root/'result.json');process=load(root/'process/result.json')
        require(supported_specification(spec) and spec['schema_version'] in (3,5,6) and
                spec['cooperative_runtime_capture'] is True and result['validity']=='valid' and
                result['assertion_status']=='passed' and process['execution']=='completed' and
                process['all_processes_closed'] is True and process['runtime_provenance']=='loaded_files_captured' and
                runtime['source_closure']==self.runtime['source_closure'] and runtime['build_flags']==self.runtime['build_flags'],
                'stock_psi_native_gate_not_accepted')
        inventory=audit_junit(root/'native.xml',spec['expected_test_ids'],full_names=spec['schema_version']==6)
        require(inventory==result['inventory'] and inventory['expected']>0 and
                inventory['assertion_status']=='passed',
                'stock_psi_native_gate_inventory_changed')
        policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',
            memory_bytes=spec['process_limits']['memory_bytes'],tasks=spec['process_limits']['tasks'],cooperative_capture=True)
        audit_contained_attempt(root/'process',runtime,policy,auditable=True)
        _write(self.metadata/'native-gate-accepted.json',dict(result=file_record(root/'result.json'),inventory=inventory,
            source_closure=runtime['source_closure'],native_execution_verified=False,scientific_verdict=None))

    def _owner_closed(self,record):
        from .contained_process import inspect
        owner=load(_bound(record));old=validate_request(load(_bound(owner['request'])))
        require(_matrix_input(old)==self.matrix_input_sha256 and
                old['execution_root']==self.q['execution_root'] and old['job_id']!=self.q['job_id'],
                'stock_psi_shared_owner_request_changed')
        state=inspect(Path(owner['controller_directory']))
        require(state['all_processes_closed'] and state['binding']==owner['controller_binding'] and
                owner['pid']==state['binding']['initial_main_pid'],'stock_psi_shared_owner_live_or_changed')
        roots=[self.data/'experiments/timelearner'/old['job_id'],self.base/'readbacks'/old['job_id']]
        roots+=list((self.base/'readbacks').glob(old['job_id']+'-*'))
        bindings=[]
        for root in roots:
            require(not root.is_symlink() and root.resolve(strict=True)==root,'stock_psi_shared_root_alias')
            for request in root.glob('**/contained/request.json'):
                observed=inspect(request.parent)
                require(observed['all_processes_closed'],'stock_psi_shared_late_group_live')
                bindings.append(observed['binding']['sha256'])
        return dict(owner=record,original_request=owner['request'],native_group_bindings=sorted(bindings),
                    all_original_groups_closed=True,original_owner_and_files_unchanged=True)

    def _verify_handoff(self,record,expected_request):
        from .external_archive import resolve,_root
        from .model_identity import canonical_model_sha256 as sha
        from .resource_reservations import Reservations
        root=_root(self.q['archive_root']);handoff=load(_bound(record))
        require(handoff['kind']=='timelearner_stock_psi_storage_handoff' and handoff['schema_version']==1 and
                handoff['matrix_input_sha256']==self.matrix_input_sha256 and
                handoff['primary_objects_archive_owned'] is True,'stock_psi_previous_storage_handoff')
        catalogue_path=resolve(handoff['catalogue_archive_reference'],root)
        catalogue=load(catalogue_path)
        old=validate_request(load(_bound(expected_request)))
        data=self.data/'experiments/timelearner'/old['job_id']
        require(catalogue==load(_bound(handoff['catalogue_file'])) and
                catalogue['producer_request']==expected_request and catalogue['original_data_root']==str(data) and
                catalogue['matrix_input_sha256']==self.matrix_input_sha256 and
                catalogue['sha256']==sha({k:v for k,v in catalogue.items() if k!='sha256'}),
                'stock_psi_archive_catalogue_changed')
        actual={'primary/'+p.relative_to(data).as_posix():p for p in data.rglob('*') if p.is_file()}
        require(actual and set(actual)=={k for k in catalogue['files'] if k.startswith('primary/')},
                'stock_psi_archive_primary_inventory_changed')
        for name,path in actual.items():
            require(catalogue['files'][name]['source_logical_path']==str(path) and
                    file_record(path)==catalogue['files'][name]['source'],'stock_psi_archive_original_changed')
        for row in catalogue['files'].values():
            actual=_bound(row['source']);archived=resolve(row['archive_reference'],root)
            archived_record=file_record(archived)
            require(archived_record['sha256']==row['source']['sha256'] and
                    archived_record['size']==row['source']['size'],'stock_psi_archived_source_changed')
        require(handoff['volume_registry']==old['volume_registry'],'stock_psi_handoff_registry_changed')
        snapshot=Reservations.read_snapshot(Path(handoff['volume_registry']))
        leases=[v for v in snapshot['leases'] if v['token']==handoff['volume_token']]
        require(len(leases)==1 and leases[0]['state']=='released' and leases[0]['job_id']==old['job_id'] and
                leases[0]['demands']==dict(disk_bytes=old['limits']['maximum_total_data_bytes']) and
                len(leases[0]['resources'])==1 and leases[0]['resources'][0]['canonical_path']==str(data),
                'stock_psi_original_volume_handoff_not_released')
        self._verify_root_handoff(handoff,old,expected_request)
        return handoff

    def _verify_root_handoff(self,handoff,old,expected_request):
        from .resource_reservations import Reservations
        from .external_archive import resolve
        from .native_evidence import parse_json_bytes
        from .model_identity import canonical_model_sha256 as sha
        roots=root_output_roots(old)
        require(handoff.get('root_volume_registry')==old['root_volume_registry'] and
                handoff.get('root_output_roots')==[str(p) for p in roots] and
                handoff.get('root_handoff_protocol')=='verified_catalogue_in_root_lease_release_note_v1',
                'stock_psi_previous_root_handoff_scope')
        snapshot=Reservations.read_snapshot(Path(old['root_volume_registry']))
        leases=[v for v in snapshot['leases'] if v['token']==handoff.get('root_volume_token')]
        require(snapshot['schema_version']==4 and snapshot['disk_device']==Path(old['execution_root']).stat().st_dev and
                len(leases)==1 and leases[0]['state']=='released' and leases[0]['job_id']==old['job_id']+'-root' and
                leases[0]['demands']==dict(disk_bytes=old['limits']['maximum_root_new_bytes']) and
                [(r['canonical_path'],r['access']) for r in leases[0]['resources']]==sorted((str(p),'write') for p in roots),
                'stock_psi_previous_root_quantity_not_released')
        note=parse_json_bytes(leases[0]['release_note'].encode('utf8'))
        require(type(note) is dict and set(note)=={'kind','schema_version','catalogue_archive_reference'} and
                note['kind']=='stock_psi_root_handoff' and type(note['schema_version']) is int and note['schema_version']==1,
                'stock_psi_previous_root_release_note')
        catalogue=load(resolve(note['catalogue_archive_reference'],self.archive))
        require(catalogue['kind']=='timelearner_stock_psi_root_placement' and catalogue['schema_version']==1 and
                catalogue['sha256']==sha({k:v for k,v in catalogue.items() if k!='sha256'}) and
                catalogue['producer_request']==expected_request and
                catalogue['matrix_input_sha256']==self.matrix_input_sha256 and
                catalogue['root_volume_registry']==old['root_volume_registry'] and
                catalogue['root_volume_token']==handoff['root_volume_token'] and
                catalogue['root_disk_root']==old['execution_root'] and catalogue['root_output_roots']==[str(p) for p in roots] and
                catalogue['maximum_root_new_bytes']==old['limits']['maximum_root_new_bytes'] and
                catalogue['all_private_root_files_archive_owned'] is True,
                'stock_psi_previous_root_catalogue_changed')
        actual=_archive_files({'root-'+str(i):p for i,p in enumerate(roots) if p.exists()})
        require(set(actual)==set(catalogue['files']),'stock_psi_previous_root_inventory_changed')
        for name,row in catalogue['files'].items():
            require(str(actual[name]['path'])==row['source_logical_path'] and
                    file_record(actual[name]['target'])==row['source'],'stock_psi_previous_root_original_changed')
            archived=file_record(resolve(row['archive_reference'],self.archive))
            require(all(archived[k]==row['source'][k] for k in ('sha256','size')),
                    'stock_psi_previous_root_archive_changed')

    def _prior_batches(self):
        rows=[];self.prior_owner_proofs=[]
        for record in self.q['prior_batches']:
            terminal=load(_bound(record))
            require(terminal['kind']=='timelearner_stock_psi_matrix_execution' and terminal['schema_version']==1 and
                    terminal['matrix_input_sha256']==self.matrix_input_sha256 and
                    terminal['full_case_registry']==list(CASE_IDS) and terminal['all_owned_native_groups_closed'] is True,
                    'stock_psi_prior_batch_identity')
            proof=self._owner_closed(terminal['owner']);self.prior_owner_proofs.append(proof)
            self._verify_handoff(terminal['storage_handoff'],proof['original_request'])
            require(self.q['shared_admission'] is not None and
                    terminal['shared_admission']==self.q['shared_admission'],'stock_psi_prior_admission_changed')
            rows.extend(terminal['cases'])
        return rows

    def _reuse_admission(self):
        from .stock_gen_psi_matrix import audit_preflight,audit_dynamic_controls
        from .model_identity import canonical_model_sha256 as sha
        shared=load(_bound(self.q['shared_admission']))
        require(set(shared)=={'kind','schema_version','matrix_id','matrix_input_sha256','matrix_declaration_sha256',
                'runtime_fingerprint','owner','preflights','controls','condition_fingerprints','sha256'} and
                shared['kind']=='timelearner_stock_psi_shared_admission' and shared['schema_version']==1 and
                shared['sha256']==sha({k:v for k,v in shared.items() if k!='sha256'}) and
                shared['matrix_id']==self.q['matrix_id'] and shared['matrix_input_sha256']==self.matrix_input_sha256 and
                shared['matrix_declaration_sha256']==self.declaration['sha256'] and
                shared['runtime_fingerprint']==self.runtime['runtime_fingerprint'] and
                any(p['owner']==shared['owner'] for p in self.prior_owner_proofs),
                'stock_psi_shared_admission_identity')
        owner_proof=self._owner_closed(shared['owner'])
        preflights={k:_bound(v) for k,v in shared['preflights'].items()}
        controls={name:{k:_bound(v) for k,v in values.items()} for name,values in shared['controls'].items()}
        report=audit_dynamic_controls(self.jobs,controls,preflight_manifests=preflights)
        require(report['status']=='factor_response_observed_in_checked_data','stock_psi_shared_effect_not_accepted')
        identities={name:audit_preflight(preflights[name],self.jobs[name])[0] for name in CASE_IDS}
        self.conditions={name:_condition(self.jobs[name],identities[name],self.runtime,self.patterns,
            self.declaration['profile_family_intervention'],self.q['limits']) for name in CASE_IDS}
        require({k:v['condition_fingerprint'] for k,v in self.conditions.items()}==shared['condition_fingerprints'],
                'stock_psi_shared_condition_changed')
        _write(self.metadata/'admission-reused.json',dict(shared_admission=self.q['shared_admission'],owner_closure=owner_proof,
            original_controls_reaudited=54,new_control_runs=0,original_files_rewritten=False,
            original_storage_ownership_changed=False,native_execution_verified=False,scientific_verdict=None))
        self.shared_admission=self.q['shared_admission']
        return identities

    def guard(self):
        from .owned_python_job import _allocated_output_bytes
        with self.mutex:
            require(not self.errors,'stock_psi_monitor_failed')
            if controller_covered(self.q):self._require_controller_coverage()
            pending=self.postprocessing_pending
            if pending is not None and pending.exists() and self.postprocessing_started is None:
                if load(pending).get('all_processes_closed') is True:
                    # The production runner performs its own primary audit
                    # after this receipt, before returning to our callback.
                    age=max(0.,time.time()-pending.stat().st_mtime)
                    self._begin_postprocessing(time.monotonic()-age)
            require(time.monotonic()-self.started<self.q['limits']['maximum_whole_seconds'] and
                    not (self.controls/'cancel.request').exists(),'stock_psi_cancel_or_whole_budget')
            require(self.archive_started is None or time.monotonic()-self.archive_started<self.q['limits']['archive_wall_seconds'],
                    'stock_psi_archive_wall_budget')
            require(self.phase_deadline is None or time.monotonic()<self.phase_deadline,
                    'stock_psi_postprocessing_wall_budget')
            require(file_record(self.request)==self.request_record,'stock_psi_request_changed')
            for row in self.records:_bound(row)
            for volume,floor in ((self.base,'minimum_root_free_bytes'),(self.data,'minimum_data_free_bytes')):
                require(shutil.disk_usage(volume).free>=self.q['limits'][floor],'stock_psi_disk_floor')
            require(shutil.disk_usage(self.archive).free>=archive_capacity_required(self.q['limits'],
                    self.archive_published_bytes+self.archive_inflight_bytes),
                    'stock_psi_archive_capacity_lost')
            require(sum(_allocated_output_bytes(p) for p in self.metadata_roots if p.exists())<=
                    self.q['limits']['maximum_root_new_bytes'] and
                    _allocated_output_bytes(self.output)<=self.q['limits']['maximum_total_data_bytes'],
                    'stock_psi_whole_output_ceiling')
            require(all(p.resolve(strict=False)==p and not p.is_symlink() for p in self.metadata_roots),
                    'stock_psi_root_scope_alias')
            if self.active is not None and self.active.exists():
                require(_allocated_output_bytes(self.active)<=self.q['limits']['maximum_stage_bytes'],
                        'stock_psi_stage_output_ceiling')
            for registry,lease in self.leases:registry.heartbeat(lease['token'],ttl_seconds=600)

    def _watch(self):
        while not self.stop_event.wait(10):
            try:self.guard()
            except BaseException as error:
                from .contained_process import stop
                self.errors.append(str(error))
                for root in list(self.native_roots)+list(self.edit_roots):
                    for request in root.glob('**/contained/request.json'):
                        try:stop(request.parent)
                        except BaseException:pass
                import _thread
                _thread.interrupt_main()
                return

    def _capacity_pause(self):
        limits=self.q['limits']
        require(self.waited_seconds<limits['capacity_wait_seconds'],'stock_psi_capacity_wait_exhausted')
        before=time.monotonic();time.sleep(min(15,limits['capacity_wait_seconds']-self.waited_seconds))
        self.waited_seconds+=time.monotonic()-before

    def _wait_capacity(self, *, edit=False):
        limits=self.q['limits']
        wanted=stage_demands(self.q,edit=edit);memory=wanted['memory_bytes']
        if self.registry.managed_units:wanted['tasks']=limits['controller_tasks']+limits['native_tasks']
        while True:
            self.guard();state=self.registry.inspect();available=state['available']
            require(all(v<=self.registry.capacity[k] for k,v in wanted.items()),'stock_psi_quantity_capacity_too_small')
            require(self.q['limits']['maximum_stage_bytes']<=self.volume.capacity['disk_bytes'],
                    'stock_psi_volume_quantity_capacity_too_small')
            physical=int(next(v.split()[1] for v in Path('/proc/meminfo').read_text().splitlines()
                              if v.startswith('MemAvailable:')))*1024
            if all(available[k]>=v for k,v in wanted.items()) and physical>=memory:return wanted
            self._capacity_pause()

    def _reserve_native(self, job_id, resources):
        from .resource_reservations import ReservationError
        while True:
            demands=self._wait_capacity()
            try:return self.registry.reserve(job_id,resources,ttl_seconds=600,demands=demands)
            except ReservationError as error:
                if str(error) not in ('reservation_capacity_exhausted','reservation_resource_conflict'):raise
                self.guard();self._capacity_pause()

    def _begin_postprocessing(self,begun):
        remaining=self.q['limits']['postprocessing_wall_seconds']-self.postprocessing_elapsed
        require(remaining>0,'stock_psi_postprocessing_wall_budget')
        self.postprocessing_started=begun;self.phase_deadline=begun+remaining

    def _finish_postprocessing(self):
        with self.mutex:
            if self.postprocessing_started is not None:
                self.postprocessing_elapsed+=time.monotonic()-self.postprocessing_started
            self.postprocessing_started=None;self.phase_deadline=None;self.postprocessing_pending=None

    def _postprocess(self, callback, result):
        """One aggregate primary-audit/projection budget across the party."""
        self.guard()
        with self.mutex:
            if self.postprocessing_started is None:self._begin_postprocessing(time.monotonic())
        try:
            self.guard();value=callback(result);gc.collect()
            require(_resident_bytes()<=self._controller_resident_limit(),
                    'stock_psi_release_full_history_before_native_export')
            self.guard();return value
        finally:self._finish_postprocessing()

    def native(self, mode, job_path, output, wall, source=None, *, postprocess=None):
        from .native_pipeline_worker import run_job,audit_run_manifest
        from .contained_process import inspect
        from .process_runner import verify_runtime
        output=Path(output);self.native_roots.append(output)
        resources=native_resources(actor=SOURCE,sdk=self.sdk,controls=self.controls,metadata=self.metadata,
            runtime_directory=Path(self.runtime['executable']['path']).parent,data_directory=self.output,source=source)
        lease=self._reserve_native(self.q['job_id']+'-'+output.name,resources)
        with self.mutex:self.leases.append((self.registry,lease));self.active=output
        try:
            if postprocess is not None:self.postprocessing_pending=output/'process/result.json'
            _write(self.metadata/(output.name+'-reservation.json'),dict(pool=lease,whole_volume=self.volume_lease['token'],
                whole_root=self.root_lease['token']))
            source_record=file_record(Path(source)) if source is not None else None
            policy=dict(kind='timelearner_native_process_policy',schema_version=1,backend='bound_cgroup',
                        memory_bytes=self.q['limits']['native_memory_bytes'],tasks=self.q['limits']['native_tasks'],cooperative_capture=True)
            result=run_job(mode,job_path,source,Path(self.q['runtime_manifest']['path']),output,wall,process_policy=policy)
            require(inspect(output/'process/contained')['all_processes_closed'],'stock_psi_native_group_live')
            audit_run_manifest(output/'run-manifest.json');verify_runtime(self.runtime)
            require(result['runtime_fingerprint']==self.runtime['runtime_fingerprint'] and result['validity']=='valid',
                    'stock_psi_native_result_not_valid')
            require(source is None or file_record(Path(source))==source_record,'stock_psi_native_source_file_changed')
            self.guard()
            return self._postprocess(postprocess,result) if postprocess is not None else result
        finally:
            if postprocess is not None:self._finish_postprocessing()
            closed=not (output/'process/contained/request.json').exists() or inspect(output/'process/contained')['all_processes_closed']
            if closed and postprocess is not None:gc.collect()
            self._finish_native_lease(lease,output,closed=closed,postprocess=postprocess)

    def _controller_resident_limit(self):
        return self.q['limits']['controller_memory_bytes'] if controller_covered(self.q) else GIB

    def _require_controller_coverage(self):
        lease=self.controller_lease
        require(lease is not None and (self.registry,lease) in self.leases,
                'stock_psi_controller_quantity_missing')
        rows=[r for r in self.registry.inspect()['leases'] if r['token']==lease['token']]
        require(len(rows)==1 and rows[0]['state']=='held' and rows[0]['owner']==lease['owner'] and
                rows[0]['job_id']==self.q['job_id']+'-controller' and
                rows[0]['demands']==dict(slots=1,memory_bytes=self.q['limits']['controller_memory_bytes'],disk_bytes=0),
                'stock_psi_controller_quantity_changed')

    def _finish_native_lease(self,lease,output,*,closed,postprocess):
        if not closed:return
        if controller_covered(self.q):self._require_controller_coverage()
        if controller_covered(self.q) or postprocess is None or _resident_bytes()<=GIB:
            with self.mutex:
                self.registry.release(lease['token'],note='Own native group closed; original outcomes retained.')
                self.leases.remove((self.registry,lease));self.active=None
        else:
            self.retained_primary_leases.append(lease['token'])
            _write(self.metadata/(output.name+'-controller-lease-retained.json'),dict(token=lease['token'],
                native_group_closed=True,controller_RSS_bytes=_resident_bytes(),
                reason='Heavy controller remains quantity-covered until owner exits and explicit recovery.',
                controller_exit_and_primary_recovery_required=True,scientific_verdict=None))

    def admission(self):
        from .stock_gen_psi_matrix import application_probe_jobs,audit_preflight,audit_dynamic_controls
        if self.q['shared_admission'] is not None:return self._reuse_admission()
        preflights,controls,identities={},{},{}
        for name in CASE_IDS:
            output=self.output/(name+'-preflight')
            self.native('preflight',self.job_paths[name],output,self.q['limits']['preflight_wall_seconds'])
            preflights[name]=output/'run-manifest.json'
            identities[name],_=audit_preflight(preflights[name],self.jobs[name])
        for name in CASE_IDS:
            controls[name]={}
            for key,job in application_probe_jobs(self.jobs[name]).items():
                stem=name+'-'+key;path=self.metadata/(stem+'.json');_write(path,job);output=self.output/stem
                self.native('probe',path,output,self.q['limits']['control_wall_seconds'])
                controls[name][key]=output/'run-manifest.json'
        report=audit_dynamic_controls(self.jobs,controls,preflight_manifests=preflights)
        _write(self.metadata/'application-controls.json',report)
        require(report['status']=='factor_response_observed_in_checked_data','stock_psi_factor_effect_unconfirmed')
        self.conditions={}
        for name in CASE_IDS:
            self.conditions[name]=_condition(self.jobs[name],identities[name],self.runtime,self.patterns,
                                              self.declaration['profile_family_intervention'],self.q['limits'])
            _write(self.metadata/(name+'-condition.json'),self.conditions[name])
        _write(self.metadata/'admission.json',dict(preflights={k:file_record(v) for k,v in preflights.items()},
            application_controls=file_record(self.metadata/'application-controls.json'),
            conditions={k:v['condition_fingerprint'] for k,v in self.conditions.items()},training_started=False,
            native_execution_verified=False,scientific_verdict=None))
        from .model_identity import canonical_model_sha256 as sha
        shared=dict(kind='timelearner_stock_psi_shared_admission',schema_version=1,matrix_id=self.q['matrix_id'],
            matrix_input_sha256=self.matrix_input_sha256,matrix_declaration_sha256=self.declaration['sha256'],
            runtime_fingerprint=self.runtime['runtime_fingerprint'],owner=file_record(self.metadata/'owner.json'),
            preflights={k:file_record(v) for k,v in preflights.items()},
            controls={name:{k:file_record(v) for k,v in values.items()} for name,values in controls.items()},
            condition_fingerprints={k:v['condition_fingerprint'] for k,v in self.conditions.items()})
        shared['sha256']=sha(shared)
        _write(self.metadata/'shared-admission.json',shared)
        self.shared_admission=file_record(self.metadata/'shared-admission.json')
        return identities

    def edit(self, source, case_id, phase, threshold=None):
        from .prepared_physical_export import prepare_conversion,prepare_threshold,run
        from .physical_model_data_evidence import audit_physical_model_data
        from .contained_process import inspect
        self.guard();gc.collect();self._wait_capacity(edit=True)
        # The legacy policy requires <=1GiB RSS here. The opt-in whole-owner
        # lease covers retained Python allocations through this edit as well.
        rss=_resident_bytes()
        require(rss<=self._controller_resident_limit(),'stock_psi_release_full_history_before_native_export')
        name=self.q['job_id']+'-'+str(CASE_IDS.index(case_id))+'-'+phase
        output=self.base/'readbacks'/name;self.edit_roots.append(output)
        controls=self.base/'requests'/name;inputs=self.base/'readbacks'/(name+'-inputs')
        require(all(p in self.metadata_roots for p in (controls,inputs,output)),'stock_psi_unreserved_root_edit_scope')
        plan=dict(kind='timelearner_prepared_physical_'+('conversion' if threshold is None else 'threshold')+'_plan',
            schema_version=1,source_data=file_record(source),runtime_manifest=self.q['runtime_manifest'],
            sdk_source=str(self.sdk),python_source=str(SOURCE),controls=str(controls),
            inputs=str(inputs),output=str(output),job_id=name)
        if threshold is None:plan.update(conversion_spec=dict(schema_version=1,mode='identity',resistance_bounds=[]),reference_amplitudes=[])
        else:plan['threshold']=threshold
        path=self.metadata/(case_id+'-'+phase+'-plan.json');_write(path,plan)
        (prepare_conversion if threshold is None else prepare_threshold)(path)
        run(controls,resource_registry=Path(self.q['resource_registry']))
        terminal=load(output/'terminal.json')
        require(terminal['native_process_completed'] is True and terminal['physical_roundtrip_verified'] is True and
                terminal['training_certificate_transferred'] is False and terminal['calibration_confirmed'] is False and
                inspect(output/'process/contained')['all_processes_closed'],'stock_psi_actual_model_transfer_failed')
        model=output/'native/model.json';audit_physical_model_data(load(model),frozen=True);self.guard()
        return model

    def evaluate(self, source, name, phase):
        from .physical_model_data_evidence import audit_physical_model_data
        model=load(source);audit=audit_physical_model_data(model,frozen=True);before=file_record(source)
        job=evaluation_job(name,self.jobs[name],model,self.patterns,phase,attempt_id=self.q['job_id'])
        path=self.metadata/(name+'-'+phase+'.json');_write(path,job);output=self.output/(name+'-'+phase)
        result=self.native('physical-model-evaluate',path,output,self.q['limits']['evaluation_wall_seconds'],source)
        metrics=result['analysis']['metrics']
        require(result['execution']=='completed' and result['analysis']['frozen_model_verified'] is True and
                metrics['validity']=='valid' and metrics['data_only'] and len(metrics['trials'])==8 and
                metrics['effective_threshold']==audit['effective_threshold'] and file_record(source)==before,
                'stock_psi_complete_frozen_evaluation_required')
        for i in range(8):
            observed=load(output/'native'/('trial-'+str(i)+'.json'))
            require(observed['valid'] and observed['complete'] and not observed['censored'] and
                    len(observed['samples'])==4001,'stock_psi_complete_primary_window_required')
        return dict(job=job,model=model,metrics=metrics,output=output,source_file=before)

    def run_case(self,name,initial):
        from .native_pipeline_worker import audit_execution
        from .physical_data_projection import project_file
        from .physical_threshold_proposal import propose_physical_same_matrix_threshold
        from .uniform_profile_physics import audit_uniform_profile
        from .windows_closed_frequency_recognition import frozen_binding,calibration_route
        from .physical_model_data_evidence import audit_physical_model_data
        from .owned_python_job import _source_snapshot
        from .runtime import source_closure
        require(_source_snapshot(SOURCE,self.q['actor_commit'])==self.actor_before and
                source_closure(self.sdk)==self.runtime['source_closure'],'stock_psi_case_source_changed')
        output=self.output/(name+'-train')
        def prepare_closed_train(_manifest):
            # native() retains the combined primary lease through this heavy
            # read-only audit/projection; the native group is already closed.
            native=output/'native';execution=load(native/'execution.json')
            require(load(native/'initial-state.json')['identity']==initial,'stock_psi_Train_differs_from_preflight')
            audited=audit_execution('train',native,self.jobs[name]);bound=eligible_training(execution,audited)
            package=native/execution['package_path'];package_record=file_record(package)
            _write(self.metadata/(name+'-full-primary-audit.json'),dict(audit=audited,source_execution=file_record(native/'execution.json'),
                source_package=package_record,full_primary_history_checked=True,**bound,scientific_verdict=None))
            actual=load(package)
            physics=audit_uniform_profile(initial,actual['neuron']['graph']['identity'])
            _write(self.metadata/(name+'-growth-physics.json'),physics)
            del actual;gc.collect()
            data=self.metadata/(name+'-physical-model-DATA.json')
            projection=project_file(package,data,expected_bytes=package_record['size'],expected_sha256=package_record['sha256'],
                                    maximum_source_bytes=4*GIB,maximum_output_bytes=128*1024**2)
            require(projection['model_revision']==execution['model_revision'],'stock_psi_projection_actual_model_changed')
            _write(self.metadata/(name+'-physical-projection.json'),projection)
            return data,bound,package_record
        data,bound,package_record=self.native('train',self.job_paths[name],output,
            self.q['limits']['train_wall_seconds'],postprocess=prepare_closed_train)
        gc.collect()
        recognition=self.edit(data,name,'conversion');baseline=self.evaluate(recognition,name,'baseline')
        proposal=propose_physical_same_matrix_threshold(baseline['output']/'native',baseline['job'],baseline['model'])
        _write(self.metadata/(name+'-threshold-proposal.json'),proposal)
        route=calibration_route(proposal,audit_physical_model_data(baseline['model'],frozen=True)['effective_threshold'])
        if route['threshold_candidate_created']:
            selected=self.edit(recognition,name,'threshold',route['selected_threshold'])
        else:selected=recognition
        require(audit_physical_model_data(load(selected),frozen=True)['effective_threshold']==route['effective_threshold'],
                'stock_psi_selected_threshold_not_applied')
        frozen=file_record(selected)
        confirmation=self.evaluate(selected,name,'confirmation') if route['threshold_candidate_created'] else None
        test=self.evaluate(selected,name,'frozen-test')
        require(file_record(selected)==frozen,'stock_psi_frozen_DATA_changed')
        measured=frozen_binding(confirmation or baseline,test,
            reference_phase='confirmation' if confirmation is not None else 'baseline')
        launch=self.train_launch_receipt(name)
        require(launch is not None,'stock_psi_completed_case_missing_Train_launch')
        row=dict(case=name,status='case_completed',condition_fingerprint=self.conditions[name]['condition_fingerprint'],
            case_attempted=True,Train_launch_receipt=launch,
            source_Train=bound,full_primary_audit=file_record(self.metadata/(name+'-full-primary-audit.json')),
            projection=file_record(self.metadata/(name+'-physical-projection.json')),frozen_DATA_file=frozen,
            source_package=package_record,baseline_run_manifest=file_record(baseline['output']/'run-manifest.json'),
            confirmation_run_manifest=None if confirmation is None else file_record(confirmation['output']/'run-manifest.json'),
            frozen_Test_run_manifest=file_record(test['output']/'run-manifest.json'),
            actual_confirmation_complete=confirmation is not None,frozen_Test_complete=True,
            training_certificate_transferred=False,full_primary_archival_pending=True,
            conversion_mode='identity',amplitude_normalization_applied=False,historical_branch_N1_scaling_applied=False,
            baseline_counts=baseline['metrics']['pooled_counts'])
        row.update(route);row.update(measured)
        _write(self.metadata/(name+'-terminal.json'),row);self.guard();return row

    def train_launch_receipt(self,name):
        """Only a verified owned native Train launch makes this cell attempted."""
        from .contained_process import inspect
        output=self.output/(name+'-train');inner=output/'process/contained'
        if not (inner/'owned-unit.json').exists():
            require(not (inner/'request.json').exists(),'stock_psi_Train_launch_state_unknown')
            return None
        state=inspect(inner);request=load(inner/'request.json')
        require(request['runtime_fingerprint']==self.runtime['runtime_fingerprint'] and
                '--timelearner-train' in request['arguments'] and
                load(output/'input/job.json')==self.jobs[name],'stock_psi_Train_launch_identity_changed')
        return dict(owned_binding=file_record(inner/'owned-unit.json'),
                    launch_request=file_record(inner/'request.json'),job=file_record(output/'input/job.json'),
                    binding_sha256=state['binding']['sha256'],native_execution_verified=False)

    def execute_case(self,name,initial):
        try:
            row=self.run_case(name,initial)
            require(row.get('Train_launch_receipt') is not None,'stock_psi_completed_case_missing_Train_launch')
            return row
        except Exception as error:
            receipt=self.train_launch_receipt(name);attempted=receipt is not None
            row=dict(case=name,status='case_invalid' if attempted else 'operational_preparation_error',
                case_attempted=attempted,cell_unexecuted=not attempted,Train_launch_receipt=receipt,
                reason=str(error),traceback=traceback.format_exc(),frozen_Test_complete=False,
                training_certificate_transferred=False,scientific_verdict=None)
            row['stop_party']=not attempted or str(error) in (
                'stock_psi_release_full_history_before_native_export','stock_psi_quantity_capacity_too_small',
                'stock_psi_volume_quantity_capacity_too_small','stock_psi_capacity_wait_exhausted')
            _write(self.metadata/(name+'-failure.json'),row)
            self.guard();require(self.closed(name),'stock_psi_failed_case_has_live_or_unknown_group')
            return row

    def closed(self,name):
        from .contained_process import inspect
        roots=[r for r in self.native_roots if r.name.startswith(name)]
        roots+= [r for r in self.edit_roots if r.name.startswith(self.q['job_id']+'-'+str(CASE_IDS.index(name))+'-')]
        return all(inspect(p.parent)['all_processes_closed'] for root in roots for p in root.glob('**/contained/request.json'))

    def _archive_store(self,path):
        from .external_archive import store,resolve
        if self.archive_started is None:self.archive_started=time.monotonic()
        self.guard();before=file_record(path);digest=before['sha256']
        reference=self.archive_references.get(digest)
        if reference is None:
            require(self.archive_published_bytes+before['size']<=self.q['limits']['maximum_archive_new_bytes'],
                    'stock_psi_archive_output_ceiling')
            require(shutil.disk_usage(self.archive).free>=self.q['limits']['archive_min_free_bytes']+before['size'],
                    'stock_psi_archive_disk_floor')
            with self.mutex:self.archive_inflight_bytes=before['size']
            try:
                reference=store(path,self.archive);archived=file_record(resolve(reference,self.archive))
                require(file_record(path)==before and archived['sha256']==digest and archived['size']==before['size'],
                        'stock_psi_archive_byte_roundtrip')
                with self.mutex:
                    self.archive_published_bytes+=before['size'];self.archive_references[digest]=reference
                    self.archive_inflight_bytes=0
            finally:
                with self.mutex:self.archive_inflight_bytes=0
        else:
            archived=file_record(resolve(reference,self.archive))
            require(file_record(path)==before and archived['sha256']==digest and archived['size']==before['size'],
                    'stock_psi_archive_byte_roundtrip')
        return before,reference

    def _publish_primary(self):
        """Actual canonical archive objects precede release of the whole volume."""
        from .external_archive import resolve,_root
        from .model_identity import canonical_model_sha256 as sha
        from .contained_process import inspect
        self.guard();gc.collect();archive=_root(self.q['archive_root'])
        require(all(inspect(p.parent)['all_processes_closed'] for root in self.native_roots+self.edit_roots
                    for p in root.glob('**/contained/request.json')),'stock_psi_publication_group_live')
        roots={'primary':self.output}
        roots.update({'metadata-'+str(i):p for i,p in enumerate(self.metadata_roots) if p.exists()})
        files={}
        for name,row in _archive_files(roots).items():
            before,reference=self._archive_store(row['target'])
            files[name]=dict(source=before,archive_reference=reference,source_logical_path=str(row['path']),
                            alias_representation=row['alias'],symlink_origin_attested=False)
        require(files,'stock_psi_archive_empty')
        catalogue=dict(kind='timelearner_stock_psi_primary_placement',schema_version=1,
            matrix_input_sha256=self.matrix_input_sha256,producer_request=self.request_record,
            original_data_root=str(self.output),files=files,original_files_unchanged=True,
            primary_objects_archive_owned=True,runtime_source_closure_archival_pending=True,scientific_verdict=None)
        catalogue['sha256']=sha(catalogue)
        path=self.metadata/'storage-catalogue.json';_write(path,catalogue)
        _,reference=self._archive_store(path)
        require(load(resolve(reference,archive))==catalogue,'stock_psi_archive_catalogue_roundtrip')
        handoff=dict(kind='timelearner_stock_psi_storage_handoff',schema_version=1,
            matrix_input_sha256=self.matrix_input_sha256,catalogue_file=file_record(path),
            catalogue_archive_reference=reference,volume_registry=str(self.volume.path),
            volume_token=self.volume_lease['token'],primary_objects_archive_owned=True,
            root_volume_registry=str(self.root_volume.path),root_volume_token=self.root_lease['token'],
            root_output_roots=[str(p) for p in self.metadata_roots],
            root_handoff_protocol='verified_catalogue_in_root_lease_release_note_v1',
            original_working_files_retained_unchanged=True,runtime_source_closure_archival_pending=True,
            scientific_verdict=None)
        handoff_path=self.metadata/'storage-handoff.json';_write(handoff_path,handoff)
        with self.mutex:
            self.volume.release(self.volume_lease['token'],note='All new primary bytes verified in canonical archive; immutable placement catalogue '+catalogue['sha256'])
            self.leases.remove((self.volume,self.volume_lease))
        return file_record(handoff_path)

    def _archive_generated_catalogue(self,path,raw):
        """Bound metadata settling to our newly written, byte-known catalogue.

        CIFS can change a just-closed file's metadata during its first read.
        Every attempt still uses the strict provenance/archive path. Neither
        other source files nor changed catalogue bytes may enter this retry.
        """
        import hashlib
        expected=self.archive/'staging'/(self.q['job_id']+'-root-placement-'+self.request_record['sha256'][:16]+'.json')
        require(type(raw) is bytes and path==expected and path.resolve(strict=True)==path and
                not path.is_symlink(),'stock_psi_generated_catalogue_scope')
        digest=hashlib.sha256(raw).hexdigest()
        metadata_error='file changed during provenance capture: '+str(path)
        for attempt in range(6):
            self.generated_catalogue_capture_attempts=attempt+1
            self.guard()
            require(path.read_bytes()==raw,'stock_psi_generated_catalogue_bytes_changed')
            try:
                before,reference=self._archive_store(path)
            except RuntimeError as error:
                if str(error)!=metadata_error or attempt==5:raise
                time.sleep(2)
                continue
            require(before['sha256']==digest and before['size']==len(raw) and path.read_bytes()==raw,
                    'stock_psi_generated_catalogue_bytes_changed')
            return before,reference

    def _publish_root_handoff(self):
        """Archive the late terminal/handoff before releasing private root bytes.

        The final catalogue lives on the archive filesystem. Its verified
        reference fits the existing release-note API; no private root file is
        created after the final inventory or release.
        """
        from .external_archive import resolve
        from .model_identity import canonical_model_sha256 as sha
        from .contained_process import inspect
        self.guard()
        require(all(inspect(p.parent)['all_processes_closed'] for root in self.native_roots+self.edit_roots
                    for p in root.glob('**/contained/request.json')),'stock_psi_root_handoff_group_live')
        roots={'root-'+str(i):p for i,p in enumerate(self.metadata_roots) if p.exists()}
        original=_archive_files(roots);files={}
        for name,row in original.items():
            before,reference=self._archive_store(row['target'])
            files[name]=dict(source=before,archive_reference=reference,source_logical_path=str(row['path']),
                            alias_representation=row['alias'],symlink_origin_attested=False)
        require(files,'stock_psi_root_handoff_empty')
        catalogue=dict(kind='timelearner_stock_psi_root_placement',schema_version=1,
            matrix_input_sha256=self.matrix_input_sha256,producer_request=self.request_record,
            root_volume_registry=str(self.root_volume.path),root_volume_token=self.root_lease['token'],
            root_disk_root=str(self.base),root_output_roots=[str(p) for p in self.metadata_roots],
            maximum_root_new_bytes=self.q['limits']['maximum_root_new_bytes'],files=files,
            all_private_root_files_archive_owned=True,original_files_unchanged=True,scientific_verdict=None)
        catalogue['sha256']=sha(catalogue)
        raw=(json.dumps(catalogue,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8')
        require(self.archive_published_bytes+2*len(raw)<=self.q['limits']['maximum_archive_new_bytes'],
                'stock_psi_archive_output_ceiling')
        staging=self.archive/'staging';staging.mkdir(exist_ok=True)
        require(not staging.is_symlink() and staging.resolve(strict=True)==staging,'stock_psi_archive_staging_alias')
        path=staging/(self.q['job_id']+'-root-placement-'+self.request_record['sha256'][:16]+'.json')
        require(not path.exists(),'stock_psi_root_catalogue_already_exists')
        self.guard()
        with self.mutex:self.archive_inflight_bytes=len(raw)
        try:
            with path.open('xb') as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
            with self.mutex:
                self.archive_published_bytes+=len(raw);self.archive_inflight_bytes=0
        finally:
            with self.mutex:self.archive_inflight_bytes=0
        _,reference=self._archive_generated_catalogue(path,raw)
        require(load(resolve(reference,self.archive))==catalogue,'stock_psi_root_catalogue_roundtrip')
        current=_archive_files(roots)
        require(set(current)==set(original) and all(
            str(current[name]['path'])==row['source_logical_path'] and
            file_record(current[name]['target'])==row['source'] for name,row in files.items()),
            'stock_psi_root_changed_during_handoff')
        self.guard();note=root_handoff_note(reference)
        # A failed COMMIT acknowledgement may mean already released. Never
        # create another private root error file after this point.
        self.root_release_started=True
        with self.mutex:
            self.root_volume.release(self.root_lease['token'],note=note)
            self.leases.remove((self.root_volume,self.root_lease))
        return reference

    def run(self):
        from .owned_python_job import _source_snapshot
        try:
            initials=self.admission()
            rows=[] if self.q['operation']=='admission' else serial_cases(self.selected,
                lambda name:self.execute_case(name,initials[name]),self.closed)
            require(_source_snapshot(SOURCE,self.q['actor_commit'])==self.actor_before,'stock_psi_actor_changed')
            storage=self._publish_primary()
            attempted={r['case'] for r in self.prior_rows+rows if r['case_attempted']}
            unexecuted=[v for v in CASE_IDS if v not in attempted]
            _write(self.metadata/'terminal.json',dict(kind='timelearner_stock_psi_matrix_execution',schema_version=1,
                execution='completed',operation=self.q['operation'],cases=rows,full_case_registry=list(CASE_IDS),case_subset=self.selected,
                matrix_input_sha256=self.matrix_input_sha256,matrix_id=self.q['matrix_id'],
                owner=file_record(self.metadata/'owner.json'),shared_admission=self.shared_admission,
                storage_handoff=storage,unexecuted_cases=unexecuted,
                previously_attempted_cases=[r['case'] for r in self.prior_rows if r['case_attempted']],
                unaccepted_cases=[v for v in CASE_IDS if v not in {r['case'] for r in self.prior_rows+rows
                                                                if r['status']=='case_completed'}],
                all_owned_native_groups_closed=True,
                complete_Test_cases=sum(r['status']=='case_completed' for r in rows),
                invalid_cases=sum(r['status']=='case_invalid' for r in rows),
                operational_preparation_errors=sum(not r['case_attempted'] for r in rows),
                archive_shared_quantity_reserved=False,archive_multiwriter_ledger_implemented=False,
                archive_published_unique_bytes=self.archive_published_bytes,archive_compression_applied=False,
                postprocessing_elapsed_seconds=self.postprocessing_elapsed,full_matrix_scientific_acceptance=False,
                root_volume_registry=str(self.root_volume.path),root_volume_token=self.root_lease['token'],
                root_disk_handoff_authority='verified_catalogue_in_root_lease_release_note_v1',
                retained_primary_lease_tokens=list(self.retained_primary_leases),
                controller_exit_and_primary_recovery_required=bool(self.retained_primary_leases),
                full_primary_archival_pending=True,scientific_verdict=None))
            self._publish_root_handoff()
            return rows
        except BaseException as error:
            if not self.root_release_started:
                _write(self.metadata/'failure.json',dict(reason=str(error),traceback=traceback.format_exc(),
                    monitor_errors=list(self.errors),no_automatic_retry=True,
                    root_quantity_token=self.root_lease['token'],root_ownership_retained=True,
                    execution_error_category='execution/data_budget_error' if any(
                        any(token in message for token in ('disk_','output_ceiling','archive_capacity'))
                        for message in [str(error),*self.errors]) else 'execution/operational_error',
                    scientific_verdict=None))
            raise
        finally:
            self.stop_event.set();self.monitor.join(timeout=15)


def run(request):
    instance=Coordinator.__new__(Coordinator)
    try:
        instance.__init__(request)
        return instance.run()
    except BaseException as error:
        if getattr(instance,'created_output',False) and not getattr(instance,'ready_for_run',False):
            _write(instance.metadata/'bootstrap-failure.json',dict(reason=str(error),traceback=traceback.format_exc(),
                root_quantity_token=instance.root_lease['token'],root_ownership_retained=True,
                no_model_retry=True,scientific_verdict=None))
            if getattr(instance,'volume_lease',None) is not None and not any(instance.output.iterdir()):
                instance.volume.release(instance.volume_lease['token'],note='Bootstrap failed before any new output or native launch.')
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('request',type=Path)
    run(parser.parse_args().request)
