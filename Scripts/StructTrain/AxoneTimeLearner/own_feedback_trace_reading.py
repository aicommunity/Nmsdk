"""Independent reading of engineering M2/2kHz own-feedback controls.

Accept the actual 13/14 columns for one/two receivers, never pad a trace.
No model execution, ownership attestation, classification or P8 admission.
Raw files and process/capture/seal must be independently bound by the caller.
"""
import csv
import math
from pathlib import Path


def need(value, reason):
    if not value:
        raise ValueError('own_feedback_'+reason)


def number(value):
    need(type(value) in (int, float) and math.isfinite(value), 'finite_number')
    return float(value)


def close(actual, expected):
    need(math.isclose(number(actual), number(expected), rel_tol=1e-11, abs_tol=1e-13), 'numerical_journal_disagrees')


def layout(receiver_count):
    need(type(receiver_count) is int and receiver_count in (1, 2), 'engineering_receiver_count')
    return dict(columns=12+receiver_count, origin=9+receiver_count,
                feedback=[10+receiver_count, 11+receiver_count],
                receivers=list(range(9, 9+receiver_count)))


def validate_rows(rows, receiver_count):
    columns = layout(receiver_count)['columns']
    need(type(rows) is list and len(rows) == 601, 'complete_601_samples')
    for tick, row in enumerate(rows):
        need(type(row) is list and len(row) == columns, 'actual_column_count')
        need(all(type(v) in (int, float) and math.isfinite(v) for v in row), 'finite_samples')
        need(row[0] == tick and abs(row[1]-tick/2000.) <= 1e-12, 'sample_clock')
    return rows


def read_trace(path, receiver_count):
    path = Path(path)
    need(0 < path.stat().st_size <= 1024**2, 'trace_size')
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = []
        for raw in csv.reader(stream):
            need(len(rows) < 601 and len(raw) == layout(receiver_count)['columns'], 'bounded_trace')
            try:
                rows.append([float(value) for value in raw])
            except ValueError as error:
                raise ValueError('own_feedback_numeric_csv') from error
    return validate_rows(rows, receiver_count)


def onsets(rows, column, threshold=.5):
    return [tick for tick, row in enumerate(rows) if row[column] > threshold and
            (tick == 0 or rows[tick-1][column] <= threshold)]


def audit_trace(rows, receiver_count, actor_ordinal, expected_source_ticks,
                feedback_latency_ticks, feedback_threshold):
    validate_rows(rows, receiver_count)
    index = layout(receiver_count)
    need(type(actor_ordinal) is int and 0 <= actor_ordinal < receiver_count, 'actor_ordinal')
    need(type(expected_source_ticks) is list and len(expected_source_ticks) == 2 and
         all(type(t) is int and 0 < t < 600 for t in expected_source_ticks) and
         expected_source_ticks == sorted(set(expected_source_ticks)), 'external_whole_M2_packet')
    need(type(feedback_latency_ticks) is int and 0 < feedback_latency_ticks < 600, 'declared_feedback_delay')
    need(number(feedback_threshold) > 0, 'feedback_threshold')
    need(onsets(rows, 2) == expected_source_ticks, 'actual_source_packet')
    selected, origin = 9+actor_ordinal, index['origin']
    need(all(row[8] == row[selected] == row[origin] for row in rows), 'own_receiver_feedback_source')
    origins = onsets(rows, origin, feedback_threshold)
    deliveries = [onsets(rows, column, feedback_threshold) for column in index['feedback']]
    need(all(ticks == [t+feedback_latency_ticks for t in origins] for ticks in deliveries), 'feedback_delivery_onsets')
    # Native FeedbackCoverage also checks event ends: shifted high/low waveforms
    # cover both edges and reject merged, shortened or censored feedback pulses.
    for column in index['feedback']:
        need(all((row[column] > feedback_threshold) ==
                 (tick >= feedback_latency_ticks and
                  rows[tick-feedback_latency_ticks][origin] > feedback_threshold)
                 for tick, row in enumerate(rows)), 'feedback_delivery_waveform')
    need(all(rows[-1][column] <= feedback_threshold for column in [origin, *index['feedback']]), 'feedback_censored_tail')
    return dict(samples=601, receiver_count=receiver_count, actual_columns=index['columns'],
                actor_ordinal=actor_ordinal, source_onset_ticks=expected_source_ticks,
                all_receiver_onset_ticks=[onsets(rows, col) for col in index['receivers']],
                selected_receiver_onset_ticks=onsets(rows, 8),
                origin_onset_ticks=origins, delivered_onset_ticks=deliveries,
                terminal_onset_ticks=[onsets(rows, col) for col in (3, 4)],
                decision_range_model_units=[min(row[7] for row in rows), max(row[7] for row in rows)],
                all_samples_checked=True, classifier_evaluated=False, full_P8_accepted=False)


def audit_rule(rows, receiver_count, journal, rules, feedback_threshold):
    validate_rows(rows, receiver_count)
    need(type(rules) is list and len(rules) == 2, 'two_local_rules')
    need(number(feedback_threshold) > 0, 'feedback_threshold')
    for rule in rules:
        need(type(rule) is dict and number(rule['trace_time_constant_s']) > 0 and
             number(rule['desired_lead_s']) >= 0 and number(rule['declared_feedback_latency_s']) >= 0 and
             number(rule['learning_rate_s']) >= 0, 'local_rule_parameters')
    feedback_columns = layout(receiver_count)['feedback']
    states = [dict(time=0., arrival=0., arrival_age=0., feedback=0., feedback_age=0.) for _ in rules]
    events, sums = [], [0., 0.]
    for tick, row in enumerate(rows):
        for path, rule in enumerate(rules):
            arrival = row[3+path] > .5 and (tick == 0 or rows[tick-1][3+path] <= .5)
            column = feedback_columns[path]
            feedback = row[column] > feedback_threshold and (tick == 0 or rows[tick-1][column] <= feedback_threshold)
            old = states[path]
            age = (row[1]-old['time'])/rule['trace_time_constant_s']
            decay = math.exp(-age)
            before = dict(time=row[1], arrival=old['arrival']*decay,
                          arrival_age=old['arrival_age']*decay+old['arrival']*age*decay,
                          feedback=old['feedback']*decay,
                          feedback_age=old['feedback_age']*decay+old['feedback']*age*decay)
            lead = (rule['desired_lead_s']+rule['declared_feedback_latency_s'])/rule['trace_time_constant_s']
            delta = 0.
            if feedback:
                delta += before['arrival_age']-lead*before['arrival']
            if arrival:
                delta -= before['feedback_age']+lead*before['feedback']
            if arrival and feedback:
                delta -= lead
            delta *= rule['learning_rate_s']
            after = dict(before)
            after['arrival'] += int(arrival)
            after['feedback'] += int(feedback)
            states[path] = after
            sums[path] += delta
            if arrival or feedback:
                events.append(dict(tick=tick, time=row[1], path=path, arrival_edge=arrival,
                                   feedback_edge=feedback, before=before, after=after, delay_increment_s=delta))
    actual = journal['local_events']
    need(type(actual) is list and len(actual) == len(events), 'local_event_coverage')
    for observed, expected in zip(actual, events):
        for key in ('tick', 'path'):
            need(type(observed[key]) is int and observed[key] == expected[key], 'local_event_identity')
        for key in ('arrival_edge', 'feedback_edge'):
            need(type(observed[key]) is bool and observed[key] is expected[key], 'local_event_edges')
        close(observed['time'], expected['time'])
        for label in ('before', 'after'):
            need(set(observed[label]) == set(expected[label]), 'complete_trace_state')
            for key, value in expected[label].items():
                close(observed[label][key], value)
        close(observed['delay_increment_s'], expected['delay_increment_s'])
    return dict(increments_s=sums, local_event_records=len(events), event_rule_recomputed=True)


def audit_edit(edit, increments_s, before_ticks, before_latent_ticks, maximum_delay_ticks=1200):
    need(type(maximum_delay_ticks) is int and maximum_delay_ticks >= 4, 'maximum_delay_ticks')
    need(type(before_ticks) is list and len(before_ticks) == 2 and
         all(type(v) is int and 1 <= v <= maximum_delay_ticks for v in before_ticks) and
         before_ticks[-1] == 4, 'external_before_ticks')
    need(type(before_latent_ticks) is list and len(before_latent_ticks) == 2 and
         all(1 <= number(v) <= maximum_delay_ticks for v in before_latent_ticks) and
         before_latent_ticks[-1] == 4, 'external_before_latent')
    need(type(increments_s) is list and len(increments_s) == 2, 'two_increments')
    need(edit['plasticity_enabled'] is True and edit['before_ticks'] == before_ticks, 'actual_edit_origin')
    for key in ('increments_s', 'before_latent_ticks', 'proposed_latent_ticks', 'latent_ticks'):
        need(type(edit[key]) is list and len(edit[key]) == 2, 'edit_vector_size')
    for actual, expected in zip(edit['increments_s'], increments_s):
        close(actual, expected)
    for actual, expected in zip(edit['before_latent_ticks'], before_latent_ticks):
        close(actual, expected)
    unbounded = before_latent_ticks[0]+number(increments_s[0])*2000.
    latent = [min(max(unbounded, 1.), float(maximum_delay_ticks)), before_latent_ticks[1]]
    ticks = [math.floor(latent[0]+.5), before_ticks[1]]
    for key in ('proposed_latent_ticks', 'latent_ticks'):
        for actual, expected in zip(edit[key], latent):
            close(actual, expected)
    need(edit['proposed_ticks'] == edit['after_ticks'] == ticks, 'rounded_physical_delay_readback')
    need(edit['clipped_paths'] == ([0] if unbounded != latent[0] else []), 'clipped_path_accounting')
    changed = ticks != before_ticks
    need(type(edit['changed']) is bool and edit['changed'] is changed, 'actual_physical_change_flag')
    need(type(edit['before_epoch']) is int and edit['resulting_epoch'] == edit['before_epoch']+int(changed), 'edit_epoch')
    need((edit['before_revision'] != edit['resulting_revision']) is changed, 'edit_revision')
    return dict(increments_s=increments_s, after_ticks=ticks, latent_ticks=latent,
                changed=changed, fixed_reference_tick_preserved=True, classification_evaluated=False)
