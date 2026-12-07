"""Change the clock of the recorded schema9 cold protocol in physical time.

Unknown frame/sample contracts fail before Calculate. Storage images, physical
windows, tolerances, search budgets and wall limits are preserved. Actual native
preflight must still verify every effective component's clock and static graph.
"""
from copy import deepcopy
from fractions import Fraction
import math

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import validate_job


def retime_declared_cold_job(job, frequency_hz, run_id):
    validate_job('train',job)
    assert type(frequency_hz) is int and frequency_hz in (2000,20000)
    assert isinstance(run_id,str) and run_id
    before=job['configuration'];old_frequency=before['model']['frequency_hz']
    assert type(old_frequency) is int and old_frequency in (2000,20000)
    assert before['schema_version']==9 and before['stimulus_profile']['frequency_hz']==old_frequency
    assert before['maximum_sample_gap']==1./old_frequency
    ratio=Fraction(frequency_hz,old_frequency)
    def frames(value):
        assert type(value) is int and value>=0
        scaled=value*ratio
        assert scaled.denominator==1 and scaled<=2**53-1
        return scaled.numerator
    changed=deepcopy(job);c=changed['configuration'];c['run_id']=run_id
    c['model']['frequency_hz']=frequency_hz;c['stimulus_profile']['frequency_hz']=frequency_hz
    c['maximum_sample_gap']=1./frequency_hz
    old_samples=before['maximum_samples']
    assert old_samples==math.ceil(before['duration']*old_frequency)+5
    new_samples=math.ceil(c['duration']*frequency_hz)+5;c['maximum_samples']=new_samples
    composite=c['composite_measurement'];assert composite['schema_version']==2
    for key in ['context_policy','geometry_policy']:
        policy=composite[key]
        assert policy['maximum_samples']==old_samples and policy['maximum_total_samples']%old_samples==0
        policy['maximum_samples']=new_samples
        policy['maximum_total_samples']=policy['maximum_total_samples']//old_samples*new_samples
    context=composite['context_policy'];context['comparison_radius_ticks']=frames(context['comparison_radius_ticks'])
    limits=composite['attempt_limits']
    assert limits['maximum_total_samples']==limits['maximum_native_probes']*old_samples
    limits['maximum_total_samples']=limits['maximum_native_probes']*new_samples
    composite['maximum_total_primary_bytes']=frames(composite['maximum_total_primary_bytes'])
    policy=composite['candidate_window_policy'];assert policy['schema_version'] in (1,2)
    # L/Ns/Rs terms and retained C0 maps describe graph features, not samples.
    # Their capacity must not become a second intervention when the clock changes.
    expected={'delay_frames_per_segment','base_left_guard_frames','base_right_guard_frames',
              'length_guard_frames','synapse_count_guard_frames','resistance_change_guard_frames',
              'capacitance_change_guard_frames','hard_first_frame','hard_last_frame','maximum_window_frames'}
    for row in policy['inputs']:
        assert set(row)==expected
        for key in expected:
            row[key]=frames(row[key]-1)+1 if key=='maximum_window_frames' else frames(row[key])
    # Two terminal lifecycle ticks are additional to the physical time budget.
    assert job['maximum_model_ticks']==math.ceil(before['maximum_model_seconds']*old_frequency)+2
    changed['maximum_model_ticks']=math.ceil(c['maximum_model_seconds']*frequency_hz)+2
    changed['sha256']=digest({k:v for k,v in changed.items()if k!='sha256'})
    validate_job('train',changed)
    report=dict(kind='timelearner_cold_frequency_intervention',schema_version=2,
        original_job_sha256=job['sha256'],changed_job_sha256=changed['sha256'],
        original_frequency_hz=old_frequency,frequency_hz=frequency_hz,
        original_maximum_samples=old_samples,maximum_samples=new_samples,
        physical_time_windows_tolerances_and_search_budgets_preserved=True,
        physical_context_radius_seconds=context['comparison_radius_ticks']/frequency_hz,
        storage_profile_definitions_unchanged=changed['profile_archives']==job['profile_archives'],
        primary_byte_capacity_ratio=dict(numerator=ratio.numerator,denominator=ratio.denominator),
        graph_feature_term_budget_unchanged=policy['maximum_feature_terms']==before['composite_measurement']['candidate_window_policy']['maximum_feature_terms'],
        native_effective_frequency_readback_still_required=True,scientific_verdict=None)
    return changed,report


def declare_native_envelope_cold_job(job):
    """Explicit intervention, never an implicit repair during frequency retiming.

    The previously declared hard interval becomes the actual requested interval.
    Reference capture and assigned-pulse basin selection remain unchanged. The
    retained reference is still required as measured evidence, not a guessed
    frame coordinate. Callers must record that this changes the window strategy.
    """
    validate_job('train',job)
    changed=deepcopy(job)
    policy=changed['configuration']['composite_measurement']['candidate_window_policy']
    assert policy['schema_version']==1 and policy['policy_id']=='reference-anchored-candidate-window-v1'
    original_policy=digest(policy)
    policy.update(schema_version=2,policy_id='declared-native-envelope-window-v2',coordinate_mode='declared_native_frame_interval')
    bounds={'hard_first_frame','hard_last_frame','maximum_window_frames'}
    for row in policy['inputs']:
        assert row['maximum_window_frames']>=row['hard_last_frame']-row['hard_first_frame']+1
        for key in set(row)-bounds:row[key]=0
    changed['sha256']=digest({k:v for k,v in changed.items()if k!='sha256'})
    validate_job('train',changed)
    return changed,dict(kind='timelearner_explicit_candidate_window_strategy_intervention',schema_version=1,
        original_job_sha256=job['sha256'],changed_job_sha256=changed['sha256'],original_policy_sha256=original_policy,
        policy_sha256=digest(policy),measurement_window_strategy_changed=True,
        captured_per_input_and_assigned_pulse_selection_unchanged=True,search_budgets_unchanged=True,
        native_support_and_new_attempt_required=True,scientific_verdict=None)
