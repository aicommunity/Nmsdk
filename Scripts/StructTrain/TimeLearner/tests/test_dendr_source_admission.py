"""Aggregation contracts; mocked gates never claim a real Native admission.

Actual waveform parsing has separate retained-trace tests. These adversarial
cases test completeness, frequency pairing and binding to committed corpora.
"""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from .. import dendr_corpus as corpus

CORPORA = Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/DendrTimeLearner2/measured-corpus-v1'


class SourceAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.initial = self.root/'historical'; self.initial.mkdir()
        self.final = self.root/'confirmation'; self.final.mkdir()
        self.gates = {}
        for span in corpus.SPANS:
            for frequency in (2000, 20000):
                document = json.loads((CORPORA/f'span{span}-f{frequency}.json').read_bytes())
                for clock in corpus.CLOCKS:
                    request = corpus.confirmation_request(document, clock)
                    path = self.final/request['id']; path.mkdir()
                    observations = [dict(id=p['id'], isi_s=p['isi_s'],
                        actual_pulse_start_ticks=p['expected_source_ticks'],
                        actual_onset_ticks=p['expected_rising_edge_ticks'],
                        pulse_high_sample_counts=p['expected_pulse_high_sample_counts'],
                        trace_bytes=123, trace_sha256='0'*64) for p in request['patterns']]
                    fake = dict(path='synthetic', size=1, sha256='1'*64)
                    self.gates[path] = dict(request=request, observations=observations,
                        gate_result=fake, native_observations=fake, runtime=fake)
                    if frequency == 2000:
                        proof = document['historical_source_proofs'][list(corpus.CLOCKS).index(clock)]
                        name = f'span{span}-f2000-{clock}-historical'
                        path = self.initial/name; path.mkdir(); self.gates[path] = proof
        self.reader = patch.object(corpus, 'audit_source_gate', side_effect=lambda p:deepcopy(self.gates[p]))
        self.reader.start(); self.addCleanup(self.reader.stop)

    def audit(self):
        return corpus.audit_corpus_confirmation(CORPORA, self.initial, self.final)

    def test_complete_pairs_include_initial_eight_and_do_not_admit_neural_training(self):
        result = self.audit()
        self.assertEqual((result['source_conditions'], result['scientific_source_windows'], result['complete_gate_reads']),
                         (20, 5600, 30))
        self.assertFalse(result['neural_training_admitted'])
        self.assertEqual(result['scientific_trains'], 0)
        for span in corpus.SPANS:
            rows = [r for r in result['conditions'] if r['nominal_span_ms'] == span]
            self.assertEqual(len({r['actual_normalized_waveforms_sha256'] for r in rows}), 1)

    def test_single_high_frequency_tick_displacement_is_rejected(self):
        key = self.final/'span25-f20000-reset_per_trial-confirmation'
        self.gates[key]['observations'][0]['actual_pulse_start_ticks'] = [21, 100, 270, 520]
        with self.assertRaisesRegex(ValueError, 'actual_waveform_changed'):
            self.audit()

    def test_missing_condition_is_rejected_even_when_all_present_gates_pass(self):
        (self.final/'span50-f20000-reset_per_trial-confirmation').rmdir()
        with self.assertRaisesRegex(ValueError, 'complete_case_set'):
            self.audit()

    def test_retained_historical_proof_cannot_be_substituted(self):
        key = self.initial/'span100-f2000-reset_per_trial-historical'
        self.gates[key]['native_observations'] = dict(path='synthetic', size=1, sha256='2'*64)
        with self.assertRaisesRegex(ValueError, 'historical_proof_changed'):
            self.audit()


if __name__ == '__main__':
    unittest.main()
