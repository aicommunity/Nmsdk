"""Named short B budgets, bounded by their own completed physical-profile pilot.

This does not admit a mass series or any other physical cell. The eight-profile
gate remains mandatory for the mass producer. No additional method condition,
technical retry, changed search budget or model calculation is introduced.
"""
import hashlib
from pathlib import Path

from .native_evidence import load, require
from .external_archive import resolve

GIB = 1024**3
CONDITION = 'dtl2_classic_span25_c1000pf_ns_canonical_b128_b'
BACKFILL_CONDITION = 'dtl2_classic_span25_c1000pf_ns_canonical_b512_b'
CONDITION_BUDGETS = {CONDITION: 128, BACKFILL_CONDITION: 512}
PILOT = 'dtl2_classic_span480_c1000pf_ns_canonical_b2048_f'
RS_CONDITIONS = {f'dtl2_classic_span25_c1000pf_rs_canonical_b{n}_b':n for n in (128,512)}
CONDITION_BUDGETS.update(RS_CONDITIONS)


def admission(context, reference, condition, *, compact=False):
    rs=condition['id'] in RS_CONDITIONS
    require(condition['id'] in CONDITION_BUDGETS and condition['method'] == 'classic' and
        condition['normalization'] == ('rs' if rs else 'ns') and condition['receiver_capacity_f'] == 1e-9 and
        condition['nominal_span_ms'] == 25 and condition['variant'] == 'B' and
        condition['initial_state']['kind'] == 'canonical' and
        condition['training']['physical_packet_limit'] == CONDITION_BUDGETS[condition['id']] and
        condition['training']['reserved_final_and_restore_presentations'] == 0,
        'short_bridge_requires_named_short_B_budget')
    p = load(resolve(reference, context)); pub = p['publication']; v = pub['packing']['verification']
    require(p['kind'] == 'dendr_timelearner2_resource_pilot_result' and
        p['execution'] == 'completed' and p['validity'] == 'valid' and
        p['scientific_trains'] == 1 and p['condition_id'] == (PILOT.replace('_ns_','_rs_') if rs else PILOT) and p['frequency_hz'] == 2000 and
        v['all_original_bytes_verified'] and pub['restoration']['source_archive_modified'] is False and
        pub['restoration']['archive_members_verified'] == v['files'], 'short_bridge_actual_profile_not_retained')
    peaks = []
    for row in p['native_resources']:
        u = row['usage']; events = dict(line.split() for line in u['kernel_values']['memory.events'].splitlines())
        require(u['kind'] == 'timelearner_closed_cgroup_resource_usage' and u['schema_version'] == 2 and
            u['includes_observer'] and u['observer_kept_cgroup_alive'] and
            u['control_group'] == u['collector_control_group'] and events['oom'] == events['oom_kill'] == '0',
            'short_bridge_unbound_or_failed_peak')
        peaks.append(int(u['kernel_values']['memory.peak']))
    require(peaks and any(r['phase'] == 'train' for r in p['native_resources']), 'short_bridge_missing_Train')
    parent = int(p['controller_resources']['memory.peak'])
    require(type(compact) is bool and (not compact or condition['id']==BACKFILL_CONDITION or rs),
        'compact_bridge_only_named_short_budgets')
    native_limit=((2 if rs else 3) if compact else 8)*GIB
    worker_limit=native_limit+2*GIB
    padded = lambda n: (n * 3 + 1) // 2
    primary = v['expanded_bytes'] + 2 * v['archive_bytes'] + 2 * pub['references']['bundle/bundle.json']['bytes']
    require(parent > 0 and min(peaks) > 0 and padded(max(peaks)) <= native_limit and
        padded(parent) <= 2 * GIB and padded(v['expanded_bytes']) <= 2 * GIB and
        padded(p['working_disk_peak_observed_bytes']) <= 8 * GIB and padded(primary) <= 3 * GIB,
        'short_bridge_measured_profile_plus_50_percent_exceeds_limits')
    return dict(kind='dendr_timelearner2_single_short_condition_resource_admission', schema_version=1,
        validity='valid', condition_id=condition['id'], source_pilot=reference, worker_host='Worker4',
        mass_series_admitted=False, reserve_factor=1.5,
        measured_native_peak_bytes=max(peaks), measured_controller_peak_bytes=parent,
        measured_primary_bytes=v['expanded_bytes'], measured_working_bytes=p['working_disk_peak_observed_bytes'],
        native_memory_bytes=native_limit, controller_memory_during_native_bytes=2*GIB,
        worker_memory_bytes=worker_limit, worker_disk_bytes=8*GIB+128*1024**2,
        primary_disk_bytes=3*GIB, source_ceiling_bytes=2*GIB,
        actual_initial_graph_requires_private_numerical_preview=True, scientific_trains_launched=0)


def stage(sdk, context, campaign, *, condition_id=CONDITION, compact=False):
    from .dendr_condition_requests import PREFIX, WORKER_FILES, concrete_job, encoded, load_matrix
    root = context.checked(); sdk = Path(sdk); matrix = load_matrix(sdk)
    require(condition_id in CONDITION_BUDGETS, 'short_bridge_requires_named_short_B_budget')
    condition = next(c for c in matrix if c['id'] == condition_id)
    require(campaign and len(campaign) <= 32 and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign),
        'short_bridge_campaign')
    intent = root/'runs/study-control/scientific-intents'/(condition_id+'-f2000.json')
    if intent.exists():
        return dict(status='existing_scientific_intent_preserved', intent=load(intent), scientific_trains_launched=0)
    dispatch = root/'runs/study-control/dispatch-intents'/(condition_id+'-f2000.json')
    if dispatch.exists():
        return dict(status='existing_dispatch_preserved', binding=load(dispatch), scientific_trains_launched=0)
    pilot = 'resource-pilot-classic-'+condition['normalization']+'-c1000pf-f2000-20261207-a1'
    source = root/'incoming'/pilot; template = load(source/'request.json')
    reference = load(root/'runs'/pilot/'terminal.json.archive.json')
    proof = admission(context, reference, condition, compact=compact)
    values = {'condition.json':condition,
        'corpus.json':load(sdk/PREFIX/'measured-corpus-v1/span25-f2000.json')}
    for name in ('kernel.json', 'receiver-archive.json'):
        raw = (source/name).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == template['files'][name], 'short_bridge_original_profile_changed')
        values[name] = load(source/name)
    job_id = 'train-'+condition_id+'-f2000-'+campaign
    values['job.json'] = concrete_job(condition, values['corpus.json'], values['kernel.json'], values['receiver-archive.json'], job_id)
    files = {name:encoded(value) for name,value in values.items()}
    for name in (*WORKER_FILES, 'dendr_short_condition_bridge.py'):
        files[name] = (Path(__file__).parent/name).read_bytes()
    runtime_gate = load(root/'runs/worker4-relocated-runtime-gate-20261210-a1/admission.json.archive.json')
    q = dict(kind='dendr_timelearner2_condition_Train', schema_version=3,
        job_id=job_id, unit='dendr-timelearner2-'+job_id, worker_host='Worker4',
        worker_sha256=hashlib.sha256(files['dendr_training_condition.py']).hexdigest(),
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items() if name!='dendr_training_condition.py'},
        archive_id=context.archive_id, storage_id=context.storage_id, condition_id=condition_id,
        admissions=template['admissions'], short_bridge_pilot=reference, short_bridge_admission=proof,
        runtime_admission=runtime_gate, resource_pilot=False, technical_repeat=False, technical_retry=False,
        included_in_method_conditions_640=True, actual_initial_graph_requires_private_numerical_preview=True,
        verified_restoration_location='executor_local', short_bridge_compact=compact,phase_scoped_cas_reservation=True)
    files['request.json'] = encoded(q); destination = root/'incoming'/job_id; destination.mkdir(exist_ok=True)
    for name,raw in files.items():
        target=destination/name
        if target.exists():require(target.read_bytes()==raw, 'short_bridge_existing_packet_changed')
        else:
            with target.open('xb') as stream:stream.write(raw)
    require({p.name for p in destination.iterdir()}==set(files), 'short_bridge_extra_packet')
    return dict(status='prepared_not_launched', job_id=job_id, condition_id=condition_id,
        request_sha256=hashlib.sha256(files['request.json']).hexdigest(), native_job_sha256=values['job.json']['sha256'],
        resource_admission=proof, scientific_trains_launched=0)
