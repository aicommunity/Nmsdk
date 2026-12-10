"""Bind every comparison model before Test; no model execution or Test input."""
from pathlib import PurePosixPath
from pathlib import Path
import json
from .dendr_variant_selection import comparison_row, propose
from .external_archive import resolve,store
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import load, require, number

SOURCE_FIELDS = {'training_terminal', 'training_result', 'Cal_terminal', 'Cal_result',
    'frozen_model', 'phase_results'}
CONTROL_KINDS = ('dendr_timelearner2_frequency_control_result',
    'dendr_timelearner2_condition_frequency_control_result')


def key(identity, frequency):
    require(type(identity) is str and identity and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789_' for c in identity) and
        type(frequency) is int and frequency in (2000,20000),
        'preTest_inventory_key')
    return identity+'-f'+str(frequency)


def sources_for_Cal(context, Cal_job_id):
    require(type(Cal_job_id) is str and Cal_job_id and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789_-' for c in Cal_job_id),'preTest_Cal_lookup_identity')
    root=context.checked();published=root/'runs'/Cal_job_id
    result_ref=load(published/'scientific-result.json.archive.json');cal=load(resolve(result_ref,context))
    train_ref=cal['primary_training_result'];train=load(resolve(train_ref,context))
    # The original path is only a catalogue lookup hint. frozen_entry checks
    # the exact retained Train terminal/index/result/model joins afterwards.
    path=PurePosixPath(train['source_snapshot']['path'])
    prefixes=(PurePosixPath('/home/user/dendr-timelearner2/readbacks'),
        PurePosixPath('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work/readbacks'))
    relative=next((path.relative_to(p) for p in prefixes if path.is_relative_to(p)),None)
    require(relative is not None and len(relative.parts)>1,'preTest_original_snapshot_lookup_scope')
    job=relative.parts[0]
    require(job and all(c in 'abcdefghijklmnopqrstuvwxyz0123456789_-' for c in job),'preTest_original_Train_lookup_identity')
    phases=('characterisation','candidate','confirmation') if cal['threshold_proposal_status']=='candidate' else ('characterisation',)
    return dict(training_terminal=load(root/'runs'/job/'terminal.json.archive.json'),training_result=train_ref,
        Cal_terminal=load(published/'terminal.json.archive.json'),Cal_result=result_ref,
        frozen_model=load(published/'physical-model.json.archive.json'),
        phase_results={phase:load(published/(phase+'-result.json.archive.json')) for phase in phases})


def frozen_entry(context, sources):
    require(set(sources) == SOURCE_FIELDS, 'preTest_requires_only_retained_Train_Cal_sources')
    row = comparison_row(context, **sources, allow_frequency_control=True)
    cal = load(resolve(sources['Cal_result'],context))
    terminal = load(resolve(sources['training_terminal'],context))
    control = terminal['kind'] in CONTROL_KINDS
    remaining = number(cal['evaluation_wall_seconds_remaining'])
    require(0 <= remaining <= 21600 and cal['physical_windows'] in (17,51) and
        cal['original_Train_changed'] is False and cal['scientific_trains'] == 0,
        'preTest_Cal_budget_or_immutable_source')
    if control:
        train = load(resolve(sources['training_result'],context))
        primary = load(resolve(train['primary_result'],context))
        require(row['frequency_hz'] == 20000 and primary['frequency_hz'] == 2000 and
            primary['condition_id'] == row['condition_id'] and primary['study_converged'] is False and
            primary['frequency_control_20000_eligible'] is True and
            primary['frequency_decision_before_cal_or_test'] is True,
            'preTest_control_without_valid_pre_Cal_primary_decision')
    return dict(inventory_key=key(row['condition_id'],row['frequency_hz']), sources=sources,
        selection_row=row, conditional_frequency_control=control,
        Cal_physical_windows=cal['physical_windows'], evaluation_wall_seconds_remaining=remaining,
        diagnostic_training=not row['training_converged'], threshold_frozen=True,
        model_bytes_frozen=True, Test_launched=False)


def required_primary_conditions(matrix):
    require(len(matrix) == 640 and len({c['id'] for c in matrix}) == 640,
        'preTest_requires_full_pinned_640_matrix')
    required = {c['id']:c for c in matrix if c['initial_state']['kind'] == 'canonical' and
        c['training']['physical_packet_limit'] == 2048}
    require(len(required) == 160 and all(sum(c['variant'] == v for c in required.values()) == 40
        for v in ('B','F','F1','F5')), 'preTest_requires_all_B_F_F1_F5_comparison_conditions')
    return required


def freeze(context, matrix, proposal_reference, source_sets):
    """All 160 B/F/F1/F5 comparison models must be source-joined.

    Other already completed B models or frequency controls can be included.
    Further locks may add such models under the same immutable proposal;
    they cannot change the comparison models or the Train/Cal choice.
    """
    required = required_primary_conditions(matrix)
    all_conditions = {c['id']:c for c in matrix}
    require(160 <= len(source_sets) <= 1280, 'preTest_complete_comparison_inventory_required')
    entries = {}; rows = []
    for sources in source_sets:
        item = frozen_entry(context,sources); row = item['selection_row']; identity = row['condition_id']
        require(identity in all_conditions and item['inventory_key'] not in entries,
            'preTest_unknown_or_duplicate_model')
        condition = all_conditions[identity]
        primary_frequency = 2000 if condition['receiver_capacity_f'] == 1e-9 else 20000
        require((item['conditional_frequency_control'] and primary_frequency == 2000 and row['frequency_hz'] == 20000) or
            (not item['conditional_frequency_control'] and row['frequency_hz'] == primary_frequency),
            'preTest_saved_frequency_role_changed')
        entries[item['inventory_key']] = item
        if not item['conditional_frequency_control'] and condition['variant'] in ('F','F1','F5'): rows.append(row)
    expected = {key(identity,2000 if c['receiver_capacity_f'] == 1e-9 else 20000) for identity,c in required.items()}
    require(expected <= set(entries), 'preTest_missing_B_F_F1_F5_model')
    proposal = load(resolve(proposal_reference,context))
    require(proposal == propose(matrix,rows), 'preTest_proposal_not_exact_complete_Train_Cal_choice')
    result = dict(kind='dendr_timelearner2_preTest_model_lock',schema_version=1,
        proposal_reference=proposal_reference, proposal_sha256=proposal['sha256'],
        required_primary_comparison_models=160, locked_model_count=len(entries),
        inventory=[entries[k] for k in sorted(entries)], all_comparison_sources_joined=True,
        threshold_or_frequency_selection_from_Test=False, Test_launched=False,
        scientific_trains=0, scientific_verdict=None)
    result['sha256'] = digest(result)
    return result


def check(lock, proposal, *, identity, frequency, Cal_result, frozen_model):
    """Launch guard. Each worker additionally revalidates its own retained Cal."""
    require(lock['kind'] == 'dendr_timelearner2_preTest_model_lock' and lock['schema_version'] == 1 and
        lock['sha256'] == digest({k:v for k,v in lock.items() if k != 'sha256'}) and
        lock['all_comparison_sources_joined'] is True and lock['required_primary_comparison_models'] == 160 and
        lock['threshold_or_frequency_selection_from_Test'] is False and lock['Test_launched'] is False,
        'preTest_lock_changed_or_incomplete')
    require(proposal['sha256'] == digest({k:v for k,v in proposal.items() if k != 'sha256'}) and
        proposal['kind'] == 'dendr_timelearner2_preTest_variant_proposal' and
        proposal['sha256'] == lock['proposal_sha256'] and proposal['Test_used'] is False and
        proposal['complete_comparison_conditions'] == 120 and proposal['complete_matched_cells'] == 40,
        'preTest_proposal_binding_changed')
    inventory = {item['inventory_key']:item for item in lock['inventory']}
    require(len(inventory) == len(lock['inventory']) == lock['locked_model_count'] and
        len(inventory) >= 160, 'preTest_lock_inventory_count')
    rows = {r['condition_id']:r for r in proposal['records']}
    require(len(rows) == len(proposal['records']) == 120, 'preTest_proposal_record_inventory')
    b_keys = set()
    for row in rows.values():
        inventory_key = key(row['condition_id'],row['frequency_hz'])
        require(inventory_key in inventory and inventory[inventory_key]['selection_row'] == row and
            inventory[inventory_key]['conditional_frequency_control'] is False,
            'preTest_comparison_model_changed')
        suffix = '_f1' if row['condition_id'].endswith('_f1') else '_f5' if row['condition_id'].endswith('_f5') else '_f'
        baseline = row['condition_id'][:-len(suffix)]+'_b'
        b_keys.add(key(baseline,row['frequency_hz']))
    require(len(b_keys) == 40 and b_keys <= set(inventory), 'preTest_missing_B_comparison_baseline')
    inventory_key = key(identity,frequency)
    require(inventory_key in inventory, 'preTest_model_not_locked')
    item = inventory[inventory_key]
    require(item['sources']['Cal_result'] == Cal_result and item['sources']['frozen_model'] == frozen_model and
        item['threshold_frozen'] is True and item['model_bytes_frozen'] is True and item['Test_launched'] is False,
        'preTest_selected_Cal_or_model_changed')
    return item


def publish_lock(context,matrix,Cal_job_ids,work,campaign):
    """Caller holds positive Main and primary-volume reservations on a server.

    Publishing an additional inventory cannot replace the first global choice.
    All physical DATA reads run on an admitted compute host, never on .14.
    No partial inventory can create the named proposal or unlock a Test.
    """
    require(160<=len(Cal_job_ids)<=1280 and len(set(Cal_job_ids))==len(Cal_job_ids),
        'preTest_publish_requires_complete_comparison_inventory')
    require(type(campaign) is str and 0<len(campaign)<=32 and
        all(c in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in campaign),'preTest_publish_campaign')
    work=Path(work).resolve(strict=True);require(work.is_dir(),'preTest_publish_work_directory_required')
    source_sets=[sources_for_Cal(context,job) for job in sorted(Cal_job_ids)]
    conditions={c['id']:c for c in matrix};rows=[]
    for sources in source_sets:
        item=frozen_entry(context,sources);row=item['selection_row']
        require(row['condition_id'] in conditions,'preTest_publish_unknown_condition')
        if not item['conditional_frequency_control'] and conditions[row['condition_id']]['variant'] in ('F','F1','F5'):
            rows.append(row)
    proposal=propose(matrix,rows)
    encoded=lambda value:(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf8')
    def immutable(path,raw):
        if path.exists():require(path.read_bytes()==raw,'preTest_published_choice_or_inventory_changed')
        else:
            with path.open('xb') as stream:stream.write(raw)
    proposal_path=work/'variant-proposal.json';immutable(proposal_path,encoded(proposal))
    proposal_ref=store(proposal_path,context)
    # Validate the entire real B/F/F1/F5 inventory before creating any named
    # global seal. An unreferenced provisional CAS object grants no authority.
    lock=freeze(context,matrix,proposal_ref,source_sets)
    lock_path=work/'model-lock.json';immutable(lock_path,encoded(lock));lock_ref=store(lock_path,context)
    seals=context.checked()/'runs/study-control/preTest-locks';seals.mkdir(parents=True,exist_ok=True)
    immutable(seals/'variant-proposal.json',proposal_path.read_bytes())
    immutable(seals/'variant-proposal.json.archive.json',encoded(proposal_ref))
    immutable(seals/(campaign+'.json'),lock_path.read_bytes())
    immutable(seals/(campaign+'.json.archive.json'),encoded(lock_ref))
    return dict(kind='dendr_timelearner2_preTest_lock_publication',schema_version=1,
        variant_proposal=proposal_ref,preTest_lock=lock_ref,locked_model_count=lock['locked_model_count'],
        selected_variant=proposal['selected_variant'],Test_launched=False,native_model_calls=0,
        scientific_trains=0,scientific_verdict=None)
