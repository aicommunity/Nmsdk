"""Protocol tests with generated levels and no study inputs."""
from unittest import TestCase
from unittest.mock import patch

from .. import common_dendritic_window as adapter
from .. import common_temporal_comparison as common
from ..common_temporal_allocation import stimulus
from ..dendr_input_prediction import input_series
from ..native_evidence import EvidenceError


class CommonDendriticWindow(TestCase):
    graph = 'a'*64
    packet = common.packet((20, 85, 235, 520))

    def setUp(self):
        self.input = stimulus(self.packet)
        signal, self.edges = input_series(adapter.drive(self.input))
        samples = [dict(time=k/common.HZ, stimulus=v, lt_output=int(k == 541),
                        lt_potential=.25 if k == 541 else .05) for k,v in enumerate(signal)]
        self.row = dict(run_id='mock/reference', begin=0., pattern_isi=self.input['isi_s'],
                        model_before=self.graph, model_after=self.graph,
                        samples=samples, stimulus_times=[k/common.HZ for k in self.edges],
                        spike_times=[541/common.HZ], spike_count=1)

    def trace(self):
        return adapter._trace(self.row, self.packet, 0, self.graph, .125)

    def test_grid_and_response(self):
        self.assertEqual(self.edges, list(self.packet.ticks))
        r = common.measure(self.trace(), self.packet, self.graph, .125)
        self.assertEqual((r['spikes'], r['early'], r['late']), ([541],0,1))

    def test_binary64_interval(self):
        self.input['isi_s'][1] += 1.e-15
        with self.assertRaisesRegex(EvidenceError, 'shared_input_clock'):
            adapter.decode(self.input)

    def test_common_onset(self):
        shifted = common.packet(tuple(k+1 for k in self.packet.ticks))
        with self.assertRaisesRegex(EvidenceError, 'shared_input_clock'):
            adapter.decode(stimulus(shifted))

    def test_no_role_in_input(self):
        with self.assertRaisesRegex(EvidenceError, 'shared_input_format'):
            adapter.drive(dict(self.input, role='calibration'))

    def test_duration(self):
        self.row['samples'][39]['stimulus'] = 0.
        with self.assertRaisesRegex(ValueError, 'realized input'):
            self.trace()

    def test_moved_pulse(self):
        self.row['samples'][85]['stimulus'] = 0.
        self.row['samples'][105]['stimulus'] = 1.
        with self.assertRaisesRegex(ValueError, 'realized input'):
            self.trace()

    def test_shifted_event(self):
        self.row['spike_times'][0] += 1./common.HZ
        with self.assertRaisesRegex(EvidenceError, 'shared_event_mismatch'):
            self.trace()

    def test_incomplete(self):
        self.row['samples'].pop()
        with self.assertRaisesRegex(ValueError, 'incomplete window'):
            self.trace()

    def test_reload(self):
        t = self.trace()
        with self.assertRaisesRegex(ValueError, 'threshold'):
            common.measure(t, self.packet, self.graph, .126)
        with self.assertRaisesRegex(ValueError, 'model or run'):
            common.measure(t, self.packet, 'b'*64, .125)

    def test_changed_model(self):
        self.row['model_after'] = 'b'*64
        with self.assertRaisesRegex(EvidenceError, 'shared_observation_origin'):
            self.trace()

    def _read_model(self, effective, **fields):
        spec = dict(branch=True, frequency_hz=common.HZ, initial_isi=self.input['isi_s'],
                    neuron_class='AxoneReceiverKernel_branch_c25pf_Neuron')
        model = dict(implementation_id='test', model_revision=self.graph,
                     configuration=dict(model=spec), **fields)
        audit = dict(effective_threshold=effective)
        with patch.object(adapter, 'audit_physical_model_data', return_value=audit) as check, \
                patch.object(adapter.ev, '_audit_single', return_value=self.row):
            trace = adapter.audit_window('.', model, self.input, self.input, 'run', 'one', 0)
            check.assert_called_once_with(model, frozen=True)
        return trace

    def test_inherited_threshold(self):
        for row in self.row['samples']:
            row['lt_output'] = 0
        self.row.update(spike_times=[], spike_count=0)
        trace = self._read_model(1)
        self.assertIs(type(trace.threshold), float)
        self.assertEqual(common.measure(trace, self.packet, self.graph, 1.)['spikes'], [])

    def test_explicit_and_physical_thresholds_must_agree(self):
        self.assertEqual(self._read_model(.125, threshold=.125).threshold, .125)
        for changed in [.126, None, '0.125', True]:
            with self.subTest(changed=changed), self.assertRaisesRegex(EvidenceError, 'shared_threshold_mismatch'):
                self._read_model(.125, threshold=changed)
