"""One global F1/F5 proposal from all forty paired Train/Cal conditions.

Test may only accept or reject that proposal. It cannot select the other
relative tolerance. These functions start no models and do not alter sources.
"""
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import load, require

VARIANTS = ('F', 'F1', 'F5')
ROW_FIELDS = {'condition_id', 'frequency_hz', 'training_physical_windows',
    'calibration_success', 'Cal_early_target_response', 'training_converged',
    'training_result', 'Cal_result', 'frozen_model', 'frozen_revision', 'frozen_threshold'}


def _member(index, name, reference):
    require(index['members'].get(name) == dict(bytes=reference['bytes'], sha256=reference['sha256']),
        'variant_selection_source_index_join')


def comparison_row(context, *, training_terminal, training_result, Cal_terminal,
                   Cal_result, frozen_model, phase_results, allow_frequency_control=False):
    """Join retained, fully published Train and Cal results, never a Test file.

    phase_results maps each actually executed Cal phase to its independently
    read result reference. In a nonseparable case the only phase is the
    nonspiking characterisation. Its absence of early spikes is reported only
    as a Cal observation, not as evidence about the unmeasured final threshold.
    """
    from .external_archive import resolve
    from .dendr_evaluation import Cal_passed
    from .physical_model_data_evidence import audit_physical_model_data
    read = lambda ref: load(resolve(ref, context))
    train_end, train, cal_end, cal = map(read,
        (training_terminal, training_result, Cal_terminal, Cal_result))
    for terminal in (train_end, cal_end):
        require(terminal['execution'] == 'completed' and terminal['validity'] == 'valid',
            'variant_selection_incomplete_source')
        publication = terminal['publication']; verified = publication['packing']['verification']
        require(verified['all_original_bytes_verified'] and
            publication['restoration']['source_archive_modified'] is False and
            publication['restoration']['archive_members_verified'] == verified['files'],
            'variant_selection_source_not_fully_retained')
    train_index = read(train_end['publication']['references']['bundle/bundle.json'])
    cal_index = read(cal_end['publication']['references']['bundle/bundle.json'])
    _member(train_index, 'controller/result.json', training_result)
    _member(cal_index, 'controller/result.json', Cal_result)
    primary_kinds = ('dendr_timelearner2_resource_pilot_result','dendr_timelearner2_condition_Train_result')
    control_kinds = ('dendr_timelearner2_frequency_control_result','dendr_timelearner2_condition_frequency_control_result')
    require(type(allow_frequency_control) is bool and train_end['kind'] in
        primary_kinds + (control_kinds if allow_frequency_control else ()),
        'variant_selection_Train_frequency_role')
    require(train['full_source_join_verified'] and train['scientific_trains'] == 1 and
        train['frequency_decision_before_cal_or_test'] and not train['calibration_or_test_executed'] and
        cal['primary_training_result'] == training_result and
        cal['condition_id'] == train['condition_id'] and cal['frequency_hz'] == train['frequency_hz'] and
        cal['source_training_converged'] == train['study_converged'] and not cal['Test_launched'],
        'variant_selection_Train_Cal_or_primary_frequency_join')
    original = cal['original_source_model']
    require(any(record == dict(bytes=original['bytes'], sha256=original['sha256'])
        for record in train_index['members'].values()), 'variant_selection_original_graph_not_in_Train')
    source = read(original); model = read(frozen_model); audited = audit_physical_model_data(model, frozen=True)
    require(source['model_revision'] == train['actual_model_revision'] and
        model['model_revision'] == cal['selected_model_revision'] and
        model['source_solo_revision'] == train['actual_model_revision'] and
        cal['selected_frozen_model']['sha256'] == frozen_model['sha256'] and
        cal['selected_frozen_model']['size'] == frozen_model['bytes'] and
        audited['effective_threshold'] == cal['selected_threshold'],
        'variant_selection_selected_graph_join')
    candidate = cal['threshold_proposal_status'] == 'candidate'
    selected_member = 'controller/cases/' + ('candidate-threshold' if candidate else 'conversion') + '/native/model.json'
    _member(cal_index, selected_member, frozen_model)
    expected = {'characterisation', 'candidate', 'confirmation'} if candidate else {'characterisation'}
    require(set(phase_results) == expected and cal['physical_windows'] == 17 * len(expected),
        'variant_selection_Cal_phase_inventory')
    phases = {}
    for name, reference in phase_results.items():
        _member(cal_index, 'controller/cases/' + name + '/independent-evaluation.json', reference)
        result = read(reference)
        require(result['phase'] == name and result['physical_windows'] == 17 and
            result['full_primary_checked'] and result['actual_source_intervals_checked'] and
            result['metrics']['validity'] == 'valid', 'variant_selection_Cal_not_independently_read')
        phases[name] = result
    characterised = phases['characterisation']['metrics']
    require(characterised['effective_threshold'] == 100. and
        all(row['spike_count'] == 0 for row in characterised['trials']),
        'variant_selection_characterisation_not_nonspiking')
    if candidate:
        require(all(phases[name]['metrics']['effective_threshold'] == cal['selected_threshold']
            for name in ('candidate', 'confirmation')), 'variant_selection_Cal_threshold_changed')
    success = candidate and all(Cal_passed(phases[name]) for name in ('candidate', 'confirmation'))
    require(success == cal['calibration_success'], 'variant_selection_Cal_status_mismatch')
    return dict(condition_id=train['condition_id'], frequency_hz=train['frequency_hz'],
        training_physical_windows=train['physical_windows'], calibration_success=success,
        Cal_early_target_response=any(p['metrics']['pooled_counts']['target_trials_with_outside_spikes'] > 0
            for p in phases.values()), training_converged=train['study_converged'],
        training_result=training_result, Cal_result=Cal_result, frozen_model=frozen_model,
        frozen_revision=model['model_revision'], frozen_threshold=cal['selected_threshold'])


def propose(matrix, records):
    """Complete primary-frequency comparison; fewer physical Train windows.

    Forty pairs are mandatory even if all Cal results are negative. Cal
    failures and negative Train outcomes remain observations, not missing rows.
    """
    conditions = {c['id']: c for c in matrix if c['variant'] in VARIANTS}
    require(len(conditions) == 120 and len(records) == 120,
        'variant_selection_requires_all_120_Train_Cal_records')
    by_id = {}
    for row in records:
        require(set(row) == ROW_FIELDS and row['condition_id'] in conditions and
            row['condition_id'] not in by_id, 'variant_selection_foreign_duplicate_or_Test_input')
        condition = conditions[row['condition_id']]
        require(row['frequency_hz'] == (2000 if condition['receiver_capacity_f'] == 1e-9 else 20000) and
            type(row['training_physical_windows']) is int and
            0 < row['training_physical_windows'] <= condition['training']['physical_packet_limit'] and
            all(type(row[k]) is bool for k in ('calibration_success', 'Cal_early_target_response', 'training_converged')),
            'variant_selection_primary_frequency_or_measurements')
        by_id[row['condition_id']] = row
    require(set(by_id) == set(conditions), 'variant_selection_missing_condition')
    groups = {}
    for identity, condition in conditions.items():
        require(condition['initial_state']['kind'] == 'canonical' and
            condition['training']['physical_packet_limit'] == 2048,
            'variant_selection_not_canonical_2048')
        key = condition['source_case_id']
        group = groups.setdefault(key, {})
        require(condition['variant'] not in group, 'variant_selection_duplicate_pair')
        group[condition['variant']] = by_id[identity]
    require(len(groups) == 40 and all(set(g) == set(VARIANTS) for g in groups.values()),
        'variant_selection_incomplete_forty_pairs')
    totals = {variant: dict(training_physical_windows=sum(g[variant]['training_physical_windows'] for g in groups.values()),
        successfully_calibrated_models=sum(g[variant]['calibration_success'] for g in groups.values()))
        for variant in VARIANTS}
    comparisons = {}
    for variant in ('F1', 'F5'):
        early = [key for key, g in sorted(groups.items())
            if g[variant]['Cal_early_target_response'] and not g['F']['Cal_early_target_response']]
        fewer = totals[variant]['training_physical_windows'] < totals['F']['training_physical_windows']
        no_cal_loss = totals[variant]['successfully_calibrated_models'] >= totals['F']['successfully_calibrated_models']
        comparisons[variant] = dict(fewer_Train_presentations=fewer, no_decrease_in_calibrated_model_count=no_cal_loss,
            new_Cal_early_response_pairs=early, eligible=fewer and no_cal_loss and not early)
    chosen = next((v for v in ('F1', 'F5') if comparisons[v]['eligible']), None)
    result = dict(kind='dendr_timelearner2_preTest_variant_proposal', schema_version=1,
        complete_comparison_conditions=120, complete_matched_cells=40, primary_frequencies_only=True,
        records=[by_id[key] for key in sorted(by_id)], totals=totals, comparisons=comparisons,
        selected_variant=chosen, priority=['F1', 'F5'], Test_used=False, criterion_adopted=False,
        Cal_early_flag_scope='observed_during_executed_Cal_phases_only',
        Test_may_only_accept_or_reject=True, alternative_selection_after_Test_forbidden=True,
        scientific_verdict=None)
    result['sha256'] = digest(result)
    return result


def accept_after_Test(proposal, evaluations):
    """Detect new errors by exact trial identity, not just pooled error counts."""
    require(proposal['sha256'] == digest({k:v for k,v in proposal.items() if k != 'sha256'}) and
        proposal['kind'] == 'dendr_timelearner2_preTest_variant_proposal' and
        not proposal['Test_used'] and not proposal['criterion_adopted'], 'variant_Test_proposal_changed')
    selected = proposal['selected_variant']
    require(selected in (None, 'F1', 'F5'), 'variant_Test_unknown_proposal')
    records = {row['condition_id']: row for row in proposal['records']}
    require(set(evaluations) == set(records), 'variant_Test_requires_all_120_frozen_models')
    scored = {}
    expected = {'matrix_0'} | {f'test_{i:03}' for i in range(256)}
    for identity, item in evaluations.items():
        row = records[identity]; result = item['result']
        require(item['frozen_model'] == row['frozen_model'] and result['phase'] == 'Test' and
            result['physical_windows'] == 257 and result['full_primary_checked'] and
            result['actual_source_intervals_checked'] and result['metrics']['validity'] == 'valid' and
            result['metrics']['model_revision'] == row['frozen_revision'] and
            result['metrics']['effective_threshold'] == row['frozen_threshold'],
            'variant_Test_source_or_complete_window_join')
        trials = result['metrics']['trials']
        require(len(trials) == 257 and {t['sample_id'] for t in trials} == expected,
            'variant_Test_trial_identity_inventory')
        require(all(t['label'] == ('target' if t['sample_id'] == 'matrix_0' else 'foil') and
            t['classification'] in (('TP', 'FN') if t['sample_id'] == 'matrix_0' else ('TN', 'FP'))
            for t in trials), 'variant_Test_label_or_classification_changed')
        scored[identity] = {t['sample_id']: t for t in trials}
    regressions = []
    if selected:
        for identity in sorted(records):
            if not identity.endswith('_f'): continue
            candidate_id = identity[:-1] + selected.lower()
            require(candidate_id in records, 'variant_Test_pair_missing')
            baseline, candidate = scored[identity], scored[candidate_id]
            for sample_id in sorted(expected):
                before, after = baseline[sample_id], candidate[sample_id]
                target = sample_id == 'matrix_0'
                require(before['label'] == after['label'] == ('target' if target else 'foil'),
                    'variant_Test_label_changed')
                reasons = []
                if target and before['classification'] == 'TP' and after['classification'] == 'FN': reasons.append('new_FN')
                if not target and before['classification'] == 'TN' and after['classification'] == 'FP': reasons.append('new_FP')
                if target and not before['early_spikes'] and after['early_spikes']: reasons.append('new_early_target_response')
                if reasons: regressions.append(dict(baseline_condition=identity, candidate_condition=candidate_id,
                    sample_id=sample_id, reasons=reasons))
    return dict(kind='dendr_timelearner2_postTest_variant_acceptance', schema_version=1,
        preTest_proposal_sha256=proposal['sha256'], selected_before_Test=selected,
        criterion_adopted=selected is not None and not regressions, regressions=regressions,
        accepted_variant=selected if selected is not None and not regressions else None,
        alternative_selected_after_Test=False, complete_Test_conditions=120, scientific_verdict=None)
