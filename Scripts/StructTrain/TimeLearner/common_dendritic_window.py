"""Join one dendritic DATA recording to the common 25 ms protocol.

The independent reader owns packet selection, slot ordering and admission.
This adapter neither reads a split nor issues a training certificate. It only
takes the target and the one packet that has already been released to it.
"""
from pathlib import Path

from . import common_temporal_comparison as common
from . import dendr_evaluation as ev
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import require
from .physical_model_data_evidence import audit_physical_model_data


def decode(stimulus):
    """Check both representations; rounded intervals are not interchangeable."""
    require(type(stimulus) is dict and set(stimulus) == {'isi_s', 'expected_source_ticks'}
            and all(type(v) is list for v in stimulus.values()), 'shared_input_format')
    p = common.Packet(tuple(stimulus['expected_source_ticks']), tuple(stimulus['isi_s']))
    require(p.identities() == common.packet(p.ticks).identities()
            and p.ticks[0] == 20 and p.ticks[-1] == 520, 'shared_input_clock')
    return p


def drive(stimulus):
    """Declared input for the predictor only. Actual source samples are checked separately."""
    p = decode(stimulus)
    ticks = {k+i for k in p.ticks for i in range(common.WIDTH)}
    return dict(frequency=common.HZ, samples=[
        [k/common.HZ, float(k in ticks)] for k in range(common.END+1)])


def single_job(model, target, stimulus, run_id, sample_id):
    """Build the existing one-window native job without requiring the legacy 280 rows."""
    return _audited_job(model, target, stimulus, run_id, sample_id)[0]


def _audited_job(model, target, stimulus, run_id, sample_id):
    goal, p = decode(target), decode(stimulus)
    # Both a converted recognition model and an explicit threshold candidate
    # have a verified LTZone. Only the candidate has a top-level threshold.
    audit = audit_physical_model_data(model, frozen=True)
    threshold = float(audit['effective_threshold'])
    if 'threshold' in model:
        require(type(model['threshold']) in (int, float) and model['threshold'] == threshold,
                'shared_threshold_mismatch')
    spec = model['configuration']['model']
    require(spec['branch'] is True and spec['frequency_hz'] == common.HZ
            and spec['neuron_class'] == 'AxoneReceiverKernel_branch_c25pf_Neuron'
            and spec['initial_isi'] == list(goal.isi), 'shared_model_or_target')
    require(all(type(s) is str and s.strip() for s in (run_id,sample_id)), 'shared_identity')
    # The native recorder requires a label. It is derived from the two inputs,
    # never passed to the predictor, and is not used by the common scorer.
    trial = dict(run_id=run_id, trial_id=run_id+'/'+sample_id, sample_id=sample_id,
                 label='target' if p == goal else 'foil', pattern_hash=digest(list(p.isi)),
                 pattern_isi=list(p.isi), duration=common.END/common.HZ,
                 maximum_samples=common.END+1, reset_policy='reset_per_trial',
                 record_threshold_potential=True)
    job = dict(kind='timelearner_native_physical_model_evaluation_job', schema_version=1,
               owner_class='NNeuronTimeLearnerBranch', implementation_id=model['implementation_id'],
               source_model_data=model, run_id=run_id, maximum_model_ticks=common.END+4+common.HZ,
               coverage_policy='per_trial_windows', criterion=dict(ev.CRITERION), trials=[trial])
    job['sha256'] = digest(job)
    return job, threshold


def _trace(o, packet, slot, graph, threshold):
    """Reconcile the event log with the measured levels, including absolute onset."""
    require(type(slot) is int and slot >= 0 and o['begin'] == 0
            and o['model_before'] == o['model_after'] == graph, 'shared_observation_origin')
    samples = o['samples']

    def column(key):
        return tuple(v[key] for v in samples)

    trace = common.Trace(slot=slot, run=common.digest(o['run_id']), recording=digest(o),
                         graph=graph, threshold=threshold, isi=tuple(o['pattern_isi']),
                         time=column('time'), source=column('stimulus'),
                         output=column('lt_output'), potential=column('lt_potential'))
    result = common.measure(trace, packet, graph, threshold)
    for field, ticks in [('stimulus_times',packet.ticks), ('spike_times',result['spikes'])]:
        require(len(o[field]) == len(ticks) and all(abs(t-k/common.HZ) <= 2e-12
                for t,k in zip(o[field],ticks)), 'shared_event_mismatch')
    require(o['spike_count'] == len(result['spikes']), 'shared_count_mismatch')
    return trace


def audit_window(directory, model, target, stimulus, run_id, sample_id, slot):
    """Require the original physical model and a full verified native execution."""
    job, threshold = _audited_job(model, target, stimulus, run_id, sample_id)
    o = ev._audit_single(Path(directory), job, stimulus, common.HZ)
    return _trace(o, decode(stimulus), slot, model['model_revision'], threshold)
