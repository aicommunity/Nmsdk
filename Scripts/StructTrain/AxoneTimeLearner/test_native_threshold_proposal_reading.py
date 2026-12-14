"""Analytic comparator traces and evidence mutations; no neuron simulation."""
import copy
import math
import unittest

from Scripts.StructTrain.AxoneTimeLearner.native_threshold_proposal_reading import (
    audit_proposal,audit_series_characterization,derive_proposal)
from Scripts.StructTrain.AxoneTimeLearner.test_joint_calibration_series import series
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def pair(target=.8,foil=.2,early=.1,minimum=1e-9,maximum=1.):
    summary,windows,decl = series(n=1)
    observations,requests = [],[]
    for i,trial in enumerate(decl['trials']):
        value = windows[summary['journal'][i]['window_reference']][0]
        for tick,frame in enumerate(value['samples']):
            frame['lt_potential'] = (target if tick>=6 else early) if i==0 else foil
        observations.append(value)
        requests.append(dict(receiver_id='r1',run_id=value['run_id'],trial_id='window'+str(i),
            sample_id=trial['sample_id'],label='target' if i==0 else 'foil',pattern_isi=trial['pattern_isi'],
            source_ticks=trial['source_ticks'],frequency_hz=1000,end_tick=12,soma_channels=4))
    kwargs = dict(training_pattern_hash=digest(decl['trials'][0]['pattern_isi']),
                  minimum_threshold=minimum,maximum_threshold=maximum)
    return observations,requests,kwargs


def golden(observations,kwargs,*,target,foil,early,threshold,status):
    """Protocol fields use prescribed analytic extrema, independent of the reader."""
    rows=[]
    for i,value in enumerate(observations):
        rows.append(dict(**{k:value[k] for k in ('run_id','trial_id','sample_id','label','pattern_hash','begin','end')},
            response_begin=value['stimulus_times'][-1],response_end=value['end'],
            maximum_inside=target if i==0 else foil,maximum_outside=early if i==0 else foil,
            maximum_full=max(target,early) if i==0 else foil,observation_sha256=digest(value)))
    evidence=dict(kind='timelearner_threshold_proposal',schema_version=1,
        algorithm='nonspiking-native-ltz-bracket-v2',model_revision='a'*64,
        training_pattern_hash=kwargs['training_pattern_hash'],threshold_potential_path='$.Neuron.LTZone.Potential',
        threshold_potential_class='NPulseLTZoneCommon',minimum_threshold=kwargs['minimum_threshold'],
        maximum_threshold=kwargs['maximum_threshold'],anchor='last_stimulus',begin_offset=0.,end_offset=None,
        reject_target_outside_window=True,target_minimum_inside=target,foil_maximum_full=foil,target_maximum_outside=early,
        lower_bound=max(kwargs['minimum_threshold'],foil,early),upper_bound=min(kwargs['maximum_threshold'],target),
        threshold=threshold,status=status,trials=rows,calibrated=False,evaluation_verdict=None)
    evidence['sha256']=digest(evidence)
    return evidence


def resign(value):
    value['sha256']=digest({k:v for k,v in value.items() if k!='sha256'})


class ProposalReadingTests(unittest.TestCase):
    def test_exact_complete_evidence_and_unordered_actual_roster(self):
        values,requests,kwargs=pair()
        expected=golden(values,kwargs,target=.8,foil=.2,early=.1,threshold=.5,status='proposed')
        self.assertEqual(derive_proposal(values[::-1],requests,**kwargs),expected)
        self.assertTrue(audit_proposal(expected,values,requests,**kwargs)['complete'])

    def test_no_measured_gap_is_recomputed_from_foil(self):
        values,requests,kwargs=pair(target=.4,foil=.6)
        out=derive_proposal(values,requests,**kwargs)
        self.assertEqual((out['status'],out['threshold']),('no_measured_gap',None))
        self.assertEqual((out['lower_bound'],out['upper_bound']),(.6,.4))

    def test_early_target_potential_blocks_the_bracket(self):
        values,requests,kwargs=pair(early=.9)
        self.assertEqual(derive_proposal(values,requests,**kwargs)['status'],'no_measured_gap')
        permissive=derive_proposal(values,requests,reject_target_outside_window=False,**kwargs)
        self.assertEqual(permissive['threshold'],.5)
        self.assertEqual(permissive['target_maximum_outside'],.9)

    def test_adjacent_binary64_values_have_no_interior_threshold(self):
        values,requests,kwargs=pair(target=math.nextafter(.5,math.inf),foil=.5)
        out=derive_proposal(values,requests,**kwargs)
        self.assertEqual((out['status'],out['threshold']),('no_representable_threshold',None))

    def test_rounded_midpoint_falls_back_to_feasible_declared_minimum(self):
        minimum=math.nextafter(.5,math.inf)
        target=math.nextafter(minimum,math.inf)
        values,requests,kwargs=pair(target=target,minimum=minimum)
        self.assertEqual(derive_proposal(values,requests,**kwargs)['threshold'],minimum)

    def test_single_point_declared_bounds_can_be_feasible(self):
        values,requests,kwargs=pair(minimum=.5,maximum=.5)
        out=derive_proposal(values,requests,**kwargs)
        self.assertEqual((out['lower_bound'],out['upper_bound'],out['threshold']),(.5,.5,.5))

    def test_spiking_characterization_is_rejected(self):
        values,requests,kwargs=pair()
        value=values[0]
        value.update(spike_times=[value['begin']+.009],relative_spike_times=[.007],spike_count=1)
        for tick,frame in enumerate(value['samples']):
            frame['lt_output']=int(tick==9)
            frame['spike_history']=value['spike_times'][:] if tick>=9 else []
        with self.assertRaisesRegex(ValueError,'characterization_has_spikes'):
            derive_proposal(values,requests,**kwargs)

    def test_model_or_comparator_source_cannot_change_between_trials(self):
        for field in ('model','path','class'):
            with self.subTest(field=field):
                values,requests,kwargs=pair()
                if field=='model':
                    values[1]['model_before']=values[1]['model_after']='b'*64
                else:
                    values[1]['threshold_potential_source'][field]='$.Other.LTZone.Potential' if field=='path' else 'OtherLTZone'
                with self.assertRaisesRegex(ValueError,'physical_context_changed'):
                    derive_proposal(values,requests,**kwargs)

    def test_interior_trace_mutation_invalidates_unmodified_signed_proposal(self):
        values,requests,kwargs=pair()
        report=golden(values,kwargs,target=.8,foil=.2,early=.1,threshold=.5,status='proposed')
        values[1]['samples'][3]['lt_potential']=.9
        with self.assertRaisesRegex(ValueError,'disagrees_with_full_measured_frames'):
            audit_proposal(report,values,requests,**kwargs)

    def test_rejects_bad_external_design_and_missing_or_duplicate_trials(self):
        for variant in ('wrong_target','duplicate','missing','bounds'):
            with self.subTest(variant=variant):
                values,requests,kwargs=pair()
                if variant=='wrong_target':
                    kwargs['training_pattern_hash']='0'*64
                elif variant=='duplicate':
                    requests[1]=copy.deepcopy(requests[0])
                elif variant=='missing':
                    values.pop()
                else:
                    kwargs['minimum_threshold']=-1.
                with self.assertRaises(ValueError):
                    derive_proposal(values,requests,**kwargs)

    def test_series_no_gap_and_exhausted_budget_are_separate(self):
        for exhausted in (False,True):
            with self.subTest(exhausted=exhausted):
                state='BudgetExhausted' if exhausted else 'NoMeasuredGap'
                summary,windows,decl=series(n=1,state=state)
                target=.8 if exhausted else .2
                values,requests,kwargs=pair(target=target,foil=.2)
                for i,entry in enumerate(summary['journal']):
                    windows[entry['window_reference']]=[values[i]]
                    entry['observation_sha256']=[digest(values[i])]
                if exhausted:
                    decl['maximum_global_presentations']=summary['maximum_global_presentations']=2
                decl['recipients'][0].update(minimum_threshold=1e-9,maximum_threshold=1.)
                summary['recipients'][0]['proposal']=golden(values,kwargs,target=target,foil=.2,early=.1,
                    threshold=.5 if exhausted else None,status='proposed' if exhausted else 'no_measured_gap')
                out=audit_series_characterization(summary,windows,decl)
                self.assertTrue(out['characterization_proposals_recomputed'])
                self.assertEqual(out['recipient_decisions']['r1']['reported_state'],state)
                summary['recipients'][0]['state']='NoMeasuredGap' if exhausted else 'BudgetExhausted'
                with self.assertRaisesRegex(ValueError,'proposal_'):
                    audit_series_characterization(summary,windows,decl)

    def test_resigned_forged_evidence_is_still_rejected(self):
        for key,bad in (('threshold',.6),('calibrated',True),('schema_version',True),('extra','discarded')):
            with self.subTest(key=key):
                values,requests,kwargs=pair()
                report=golden(values,kwargs,target=.8,foil=.2,early=.1,threshold=.5,status='proposed')
                report[key]=bad
                resign(report)
                with self.assertRaisesRegex(ValueError,'disagrees_with_full_measured_frames'):
                    audit_proposal(report,values,requests,**kwargs)


if __name__=='__main__':
    unittest.main()
