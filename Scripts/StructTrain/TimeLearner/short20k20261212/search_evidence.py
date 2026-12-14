"""Read only closed search certificates and report metadata. Never open native recordings."""
import argparse
import hashlib
import json
import math
from pathlib import Path

TOLERANCES = {'F': 0., 'F1': .01, 'F5': .05}
RUNTIME = 'fab95a60809ddd096c729caa99a2bb625c8765fa028668b63e1f833f1660b39e'


def require(value, message):
    if not value:
        raise ValueError(message)


def summarize(criteria, sync):
    """Separate the effect of rescoring a fixed model from that of changing its search."""
    require(set(criteria) == set(TOLERANCES) and sync > 0, 'criteria or timing bound')
    passes = []
    for index in range(2):
        paths = None
        scores = {}
        for variant, fraction in TOLERANCES.items():
            observations = criteria[variant]['passes']
            require(len(observations) == 2, 'missing pass')
            observation = observations[index]
            rows = observation['residuals']
            if observation['status'] == 'invalid_observation':
                require(not rows and observation['within_tolerance'] is False, 'invalid measurement')
                current, scores[variant] = [], None
            else:
                require([r['input_index'] for r in rows] == list(range(4)), 'path order')
                current, accepted = [], []
                for r in rows:
                    ref = r['target_raw_potential']
                    amp = r['measured_raw_potential'] - ref
                    lo, hi = r['timing_residual_low'], r['timing_residual_high']
                    require(all(map(math.isfinite, (ref, amp, lo, hi))) and ref > 0 and lo <= hi,
                            'nonphysical residual')
                    limit = 1e-5 + fraction * ref
                    amplitude_ok, timing_ok = abs(amp) <= limit, max(abs(lo), abs(hi)) <= sync
                    require(amp == r['amplitude_residual'] and limit == r['amplitude_tolerance']
                            and amplitude_ok is r['within_amplitude'] and timing_ok is r['within_timing'],
                            'criterion mismatch')
                    accepted.append(amplitude_ok and timing_ok)
                    current.append(dict(path=r['input_index']+1, reference=ref, amplitude_error=amp,
                                        percent=100*amp/ref, timing_ms=[1000*lo, 1000*hi], timing_ok=timing_ok))
                scores[variant] = all(accepted)
                require(scores[variant] is observation['within_tolerance'] and
                        observation['status'] == ('within_tolerance' if all(accepted) else 'outside_tolerance'),
                        'pass verdict')
            if paths is not None:
                require(current == paths, 'measurement differs on rescoring')
            paths = current
        passes.append(dict(pass_number=index+1, paths=paths or None, criteria=scores))
    confirmed = {}
    for key in TOLERANCES:
        measured = [p['criteria'][key] for p in passes]
        confirmed[key] = None if None in measured else all(measured)
        require(criteria[key]['fresh_two_pass_convergence'] is all(measured), 'two-pass verdict')
    return dict(passes=passes, joint=confirmed, sync_seconds=sync)


def check_final(report, result, sync):
    require(report['source_boundary']['sha256'] == result['source_state_sha256']
            and report['model_revision'] == result['actual_model_revision']
            and report['synchronization_tolerance_s'] == sync
            and report['criteria'] == result['criteria'] and report['physical_windows'] == 60
            and report['passes'] == 2 and report['all_csvs_and_native_groups_independently_recomputed']
            and report['full_graph_checked_after_every_window'], 'restored state mismatch')
    scores = summarize(report['criteria'], sync)
    groups = report['groups']
    schedule = [('restore_before', 3)]
    schedule.extend((phase, i) for phase in ('pass1','pass2') for i in range(4))
    schedule.append(('restore_after', 3))
    require([(g['phase'],g['input_index']) for g in groups] == schedule
            and all(g['physical_windows'] == len(g['fresh_trial_ids']) == 6 for g in groups)
            and len({trial for g in groups for trial in g['fresh_trial_ids']}) == 60, 'pass schedule')
    references = report['original_reference_amplitudes']
    require(len(references) == 4 and all(x > 0 for x in references), 'reference amplitudes')
    for item in scores['passes']:
        measurements = [g['measurement'] for g in groups if g['phase'] == 'pass'+str(item['pass_number'])]
        if None in measurements:
            require(item['paths'] is None, 'incomplete measurements scored')
            continue
        anchor = measurements[-1]
        for i, (row, measured) in enumerate(zip(item['paths'], measurements, strict=True)):
            bounds = [0., 0.] if i == 3 else [
                1000*(measured['arrival']-anchor['plateau_end']),
                1000*(measured['plateau_end']-anchor['arrival'])]
            require(row['reference'] == references[i] and row['timing_ms'] == bounds and
                    row['amplitude_error'] == measured['raw_potential']-references[i], 'measurement join')
    return scores


def training_groups(independent, execution):
    """Report retained attempts, including an unconsumed partial final group."""
    audit = independent['training_audit']
    source = audit['source_audit']
    composite = source['composite_measurements']
    counts = execution['native_execution_counts']
    groups = composite['groups']
    require(audit['package_digest_verified'] and source['package_digest_verified']
            and audit['model_revision']==execution['model_revision']
            and audit['training_outcome']==execution['training_outcome']==independent['training_outcome'],
            'training identity')
    require(len(groups)==source['logical_groups']==len({g['group_id'] for g in groups})
            and sum(g['native_probes'] for g in groups)==source['native_probes']==counts['native_trials']
            and sum(g['sampled_frames'] for g in groups)==source['sampled_frames']==counts['sampled_frames'],
            'physical trial and frame totals')
    sequence = []
    for g in groups:
        require(g['sampled_frames']==g['retained_frames'] and 0<=g['native_probes']<=6
                and 0<=g['input_index']<4, 'incomplete recording inventory')
        if g['consumed']:
            require(g['native_probes']==6 and g['geometry_recomputed'] and g['measured']
                    and g['native_closure_recomputed'] and g['geometry_validity']=='valid',
                    'consumed invalid group')
        sequence.append(dict(stage=g['purpose'], path=g['input_index']+1, consumed=g['consumed'],
                             measured=g['measured'], windows=g['native_probes'], frames=g['sampled_frames'],
                             geometry=g.get('geometry_validity'), evidence=g.get('validity')))
    stages = {}
    for stage in sorted({g['stage'] for g in sequence}):
        section = [g for g in sequence if g['stage']==stage]
        stages[stage] = dict(windows=sum(g['windows'] for g in section),
                             consumed_paths=[g['path'] for g in section if g['consumed']],
                             unconsumed_windows=sum(g['windows'] for g in section if not g['consumed']))
    return dict(training_windows=counts['native_trials'], samples=counts['sampled_frames'],
                source_initial_revision=composite['source']['initial_model_revision'],
                source_revision=audit['model_revision'], restored_epoch=audit['model_epoch'],
                transcript_epoch=audit['transcript_model_epoch'], transcript_revision=source['model_revision'],
                restored_matches_initial=audit['model_revision']==composite['source']['initial_model_revision'],
                stages=stages, sequence=sequence,
                candidates_recomputed=source.get('summary',{}).get('candidates_recomputed'))


def search_row(base, primary, topology, variant):
    job = f'short20k-search-{topology}-{variant.lower()}-20261212-a1'
    parent = base/'readbacks'/'short20k-search-queue-20261212-a2'
    root = base/'readbacks'/job
    proof = primary/'runs'/'short20k-search-archive-bridge-20261212-a2'/(job+'.json')
    sources = {}
    row = dict(job=job, sources=sources, windows=None, budget_charge=None, status='pending')

    def read(path):
        require(path.stat().st_size <= 2*1024**2, 'metadata size')
        data = path.read_bytes()
        sources[str(path)] = hashlib.sha256(data).hexdigest()
        return json.loads(data)

    closure = parent/'closures'/(job+'.json')
    if not closure.is_file() or not proof.is_file():
        return row
    c, a = read(closure), read(proof)
    require(a['request_id'] == job == c['request_id'], 'closure identity')
    if c.get('skipped'):
        require(a.get('skipped') and a['reason'] == c['reason'], 'skip mismatch')
        row.update(status='skipped', reason=c['reason'], budget_charge=0)
        return row
    row.update(status='technical_incomplete', budget_charge=512)
    require(c['source_jobs'] == a['source_jobs'] == [job] and c['all_controllers_and_Native_closed'],
            'closure source')
    closed, = c['proofs']
    require(closed['job'] == job and closed['handle']['MainPID'] == '0' and closed['all_Native_closed']
            and all(s == ['released'] for s in closed['Main_states']), 'resource closure')
    if (root/'failure.json').exists():
        fail = read(root/'failure.json')
        row.update(error=fail['error'], budget_charge=fail['budget_charge_windows'])
    row['archive_verified'] = all(a.get(k) is True for k in (
        'replica_verified', 'archive_within_original_case_budget', 'resource_closure_verified',
        'source_namespace_unchanged'))
    if not row['archive_verified'] or 'error' in row or not (root/'terminal.json').exists():
        return row
    terminal, result = read(root/'terminal.json'), read(root/'result.json')
    require(terminal['case'] == result and terminal['source_unchanged'] and result['source_join_verified']
            and result['validity'] == 'valid' and result['execution'] == 'completed', 'result closure')
    control = base/'controls'/job
    selection = read(control/'selected-condition.json')
    tolerances = read(control/'train-job.json')['configuration']['search']['tolerances']
    require(tolerances == dict(amplitude_absolute=1e-5, amplitude_relative=TOLERANCES[variant], sync=.0001)
            and result['variant'] == variant and result['condition_id'] == selection['case_id']
            and result['initial_model_revision'] == selection['initial_model_revision'], 'declaration')
    count, fresh = result['train_physical_windows'], result['final_physical_windows']
    require(result['Train_CLI_calls'] == 1 and not result['automatic_retry'] and 0 <= count <= 450
            and fresh in (0, 60) and count + fresh == result['total_physical_windows'] <= 512,
            'window budget')
    detail = training_groups(read(root/'case/independent-training.json'), read(root/'case/train-native/execution.json'))
    require(detail['training_windows']==count and detail['source_initial_revision']==result['initial_model_revision']
            and detail['source_revision']==result['actual_model_revision'], 'training source mismatch')
    row['training_detail'] = detail
    start = result['case_started_unix']
    deadline = start + 7200
    require(c['case_started_unix'] == start and deadline == result['whole_case_deadline_unix']
            == c['case_deadline_unix'] == a['case_deadline_unix'] and c['maximum_archive_seconds'] == 600
            and 0 <= result['model_phase_wall_seconds'] <= 6600 and start < 1797207771, 'case clock')
    durations = {}
    for phase in ('initial-preflight', 'train', 'cold-import', 'fresh-final'):
        path = root/'case'/(phase+'-process-closed.json')
        if not path.exists():
            require((phase == 'cold-import' and not result['cold_import_verified'])
                    or (phase == 'fresh-final' and not fresh), 'missing process record')
            continue
        process = read(path)
        require(process['all_processes_closed'] and process['runtime_fingerprint'] == RUNTIME
                and process['runtime_provenance'] == 'loaded_files_captured', 'process provenance')
        durations[phase] = process['wall_seconds']
    final = None
    if fresh:
        require(result['cold_import_verified'] and result['reference_complete'], 'fresh eligibility')
        final = check_final(read(root/'case/independent-final.json'), result, tolerances['sync'])
    else:
        require(result['criteria'] is None, 'missing fresh data')
    row.update(status='closed', windows=count+fresh, budget_charge=count+fresh, training_windows=count,
               fresh_windows=fresh, outcome=result['training_outcome'], reason=result['training_reason'],
               final_status=result['final_status'], condition=result['condition_id'], scores=final,
               initial_revision=result['initial_model_revision'], final_revision=result['actual_model_revision'],
               model_phase_seconds=result['model_phase_wall_seconds'], native_wall_seconds=durations,
               case_start_unix=start, archive_recorded_unix=a['recorded_unix'])
    return row


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('base', type=Path)
    parser.add_argument('primary', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = [search_row(args.base, args.primary, t, v) for t in ('classic', 'branch') for v in TOLERANCES]
    for group in (rows[:3], rows[3:]):
        require(len({r['initial_revision'] for r in group if r['status']=='closed'}) <= 1, 'initial mismatch')
    with args.output.open('x', encoding='utf8') as stream:
        json.dump(dict(scope='Search metadata only. Null means missing or unmeasurable.', cases=rows),
                  stream, ensure_ascii=False, indent=2, allow_nan=False)
    print([r['status'] for r in rows])
