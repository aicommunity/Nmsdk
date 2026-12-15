"""First-target stopping is a necessary condition, not a Cal verdict."""
import math
from unittest import TestCase
from unittest.mock import patch

from Scripts.StructTrain.TimeLearner import dendr_evaluation as ev
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
from Scripts.StructTrain.TimeLearner.native_characterization import _diagnostic_revision
from Scripts.StructTrain.TimeLearner.sample_timing import grid_rule
from Scripts.StructTrain.TimeLearner.dendr_branch_pair import assign_bank


def example(early=.125, late=.25):
    ticks = [20,100,270,520]
    trial = dict(run_id='r',trial_id='r/t',sample_id='matrix_0',label='target',
                 pattern_hash='p',pattern_isi=[.001,.004,.0085,.0125])
    model = dict(model_revision='d',threshold=100)
    job = dict(trials=[trial],sha256='s',source_model_data=model)
    corpus = dict(frequency_hz=2000,patterns=[dict(expected_source_ticks=ticks)])
    samples = [dict(time=1+k/2000,lt_output=0,lt_potential=0) for k in range(3001)]
    samples[519]['lt_potential'] = early
    samples[520]['lt_potential'] = late
    trace = dict(trial,valid=True,complete=True,begin=1,end=2.5,censored=False,
        model_before='d',model_after='d',frequency_hz=2000,reset_policy='reset_per_trial',
        threshold_potential_source=dict(path='$.LTZone.Potential'),samples=samples,
        stimulus_times=[1+k/2000 for k in ticks],spike_count=0,spike_times=[])
    return trace,job,corpus


class TargetScreen(TestCase):
    def test_persistent_peak_cannot_certify_either_aliased_input(self):
        config = dict(model=dict(frequency_hz=20000),duration=6/20000,minimum_amplitude=.01,
            composite_measurement=dict(geometry_policy=dict(schema_version=1,maximum_inputs=4,
                maximum_samples=7,maximum_total_samples=42,repeatability_absolute=1e-10)))
        full = dict(raw=[0.,1.,2.,3.,2.,1.,0.],baseline=0.)
        missing = dict(raw=[0.]*7,baseline=0.)
        for i in (0,1):
            self.assertEqual(assign_bank([full]*6,config,i)['validity'],'ambiguous')
            self.assertIsNone(assign_bank([full]*6,config,i)['measured_maximum'])
        measured = assign_bank([full,full,full,missing,full,full],config,2)
        self.assertEqual(measured['measured_maximum']['first_sample'],3)
        with self.assertRaises(EvidenceError):
            assign_bank([full]*5,config,2)

    def test_subset_does_not_change_the_grid_tolerance(self):
        source = 'reserve-group-v1/t/sample-grid-v1/1/10000'
        tag = 'stimulus-subset-characterization-v1'
        signed = _diagnostic_revision(source,tag)
        self.assertEqual(signed,'reserve-group-v1/t/' + tag + '/sample-grid-v1/1/10000')
        self.assertEqual(_diagnostic_revision('legacy',tag),'legacy/' + tag)
        protocol = dict(schema_version=5,revision=signed,maximum_sample_gap=1/20000,
                        stimulus_profile=dict(frequency_hz=20000))
        self.assertIsNotNone(grid_rule(protocol,.0001))
        with self.assertRaises(EvidenceError):
            grid_rule(dict(protocol,revision=source+'/'+tag),.0001)

    def test_equal_or_early_stops_before_panel_creation(self):
        for early in (.25,.375):
            o,job,c = example(early)
            with patch.object(ev,'make_job',return_value=job) as prepare, \
                    patch.object(ev,'_audit_single',return_value=o):
                result,queue = ev.calibration_queue('.',job['source_model_data'],c,'r')
            self.assertEqual(prepare.call_count,1)
            self.assertEqual(queue,[])
            self.assertEqual(result['status'],'nonseparable')
            self.assertFalse(result['classification_assessed'])
            self.assertIsNone(result['threshold'])

    def test_anchor_included_and_no_threshold_from_target_only(self):
        o,j,c = example()
        result = ev.screen_target(o,j,c)
        self.assertEqual((result['early_tick'],result['post_last_tick']),(519,520))
        self.assertEqual(result['status'],'requires_Cal_foils')
        self.assertFalse(result['calibration_complete'])
        self.assertIsNone(result['threshold'])

    def test_no_decision_from_damaged_observation(self):
        for change in (lambda o:o.update(complete=False),lambda o:o.update(censored=True),
                lambda o:o['samples'].pop(),lambda o:o['samples'][15].pop('lt_potential'),
                lambda o:o['samples'][42].update(lt_potential=math.nan),
                lambda o:o['samples'][54].update(time=1.),lambda o:o['stimulus_times'].pop(),
                lambda o:o.update(model_after='z'),lambda o:o.update(spike_count=1),
                lambda o:o['samples'][34].update(lt_output=1)):
            o,j,c = example()
            change(o)
            with self.assertRaises(EvidenceError):
                ev.screen_target(o,j,c)

    def test_positive_can_only_open_the_sixteen_calibration_foils(self):
        o,j,c = example()
        foils = [dict(label='foil',sample_id=f'cal_{i:03}') for i in range(16)]
        panel = dict(j,trials=j['trials']+foils)
        with patch.object(ev,'make_job',side_effect=[j,panel]), \
                patch.object(ev,'_audit_single',return_value=o):
            result,jobs = ev.calibration_queue('.',j['source_model_data'],c,'r')
        self.assertEqual([x['trials'][0] for x in jobs],foils)
        self.assertEqual(len({x['sha256'] for x in jobs}),16)
        self.assertFalse(result['Test_used'])
