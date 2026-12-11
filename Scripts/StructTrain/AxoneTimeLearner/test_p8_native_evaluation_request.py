import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

import p8_common_input_panels as p
import p8_independent_evaluation as e
import p8_native_evaluation_request as n


class NativeEvaluationRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ['AXONE_READER_SOURCE_ROOT'])/'Bin'

    def inputs(self, span=25, count=16, policy=p.POLICIES[1], offset=0):
        panel_id = p.identifier(span, count, policy, offset)
        panel = (self.root/(p.PANEL_BASE+panel_id+'.json')).read_bytes()
        value_id = panel_id.replace('p8_inputs_', 'p8_eval_')
        raw = (self.root/(e.BASE+value_id+'.json')).read_bytes()
        corpus = (self.root/p.corpus_path(span)).read_bytes()
        source = json.loads(raw)
        frozen = dict(kind='axone_p8_external_evaluation_freeze', schema_version=1,
            run_id='pure_request_fixture/'+value_id, source_evaluation_record=p.raw_record(raw),
            export_manifest_sha256='a'*64, calibration_report_sha256='b'*64,
            tree_sha256='c'*64, source_model_sha256='c'*64, bindings_sha256='c'*64,
            recipients=[dict(receiver_id=row['receiver_id'], target_sample_id=row['target_sample_id'],
                model_sha256=hashlib.sha256(row['receiver_id'].encode()).hexdigest(),
                threshold=.0035, calibration_state='NoMeasuredGap') for row in source['recipients']])
        # These are explicitly metadata-only expectations, never archive/Cal
        # attestations. No synthetic request is published as scientific data.
        return raw, panel, corpus, frozen

    def request(self, args, phase='IndependentTest', **options):
        raw, panel, corpus, frozen = args
        return n.build(raw, panel, corpus, e.canonical(frozen), phase, **options)

    def test_phase_suite_all_durations_preserves_negative_Cal_and_cold_imports(self):
        for span in p.SPANS:
            for count in (1,16):
                with self.subTest(span=span,count=count):
                    raw,panel,corpus,frozen=self.inputs(span,count)
                    suite=n.build_phase_suite(raw,panel,corpus,e.canonical(frozen))
                    source=json.loads(raw);requests=suite['requests']
                    self.assertEqual([r['phase'] for r in requests[:2]],['IndependentTest','HistoricalReadout'])
                    self.assertEqual(suite['cold_fresh_imports_required'],source['unique_target_classes'])
                    cold=requests[2:]
                    self.assertEqual([r['first_ordinal'] for r in cold],list(range(len(cold))))
                    self.assertTrue(all(len(r['trials'])==1 for r in cold))
                    self.assertTrue(all(row['calibration_state']=='NoMeasuredGap' for r in requests for row in r['recipients']))
                    self.assertFalse(suite['runtime_admission_attested'])
                    self.assertFalse(suite['Train_reexecuted'])

    def test_native_packet_all_durations_and_cold_import_counts(self):
        for span in p.SPANS:
            for count in (1,16):
                with self.subTest(span=span,count=count):
                    raw,panel,corpus,frozen=self.inputs(span,count)
                    packet,summary=n.build_phase_packet(raw,panel,corpus,e.canonical(frozen))
                    rows=[json.loads(line) for line in packet.splitlines()]
                    source=json.loads(raw);u=source['unique_target_classes']
                    self.assertEqual(len(rows),3+u)
                    self.assertEqual(rows[0]['case_id'],frozen['run_id'])
                    self.assertEqual(rows[0]['source_evaluation_record'],p.raw_record(raw))
                    self.assertEqual(rows[0]['requests'],2+u)
                    self.assertEqual(summary['expected_windows'],264+2*u)
                    self.assertEqual(summary['expected_fresh_imports'],1+u)
                    self.assertEqual([row['request']['first_ordinal'] for row in rows[3:]],list(range(u)))
                    self.assertTrue(all(row['request']['recipients']==frozen['recipients'] for row in rows[1:]))
                    self.assertFalse(summary['runtime_admission_attested'])

    def test_all400_whole_packets_exact_phases_and_cold_ordinals(self):
        seen = set(); requests = 0
        for span in p.SPANS:
            for count in p.RECIPIENTS:
                for policy in p.POLICIES:
                    for offset in range(8):
                        args = self.inputs(span, count, policy, offset)
                        source = json.loads(args[0]); u = source['unique_target_classes']; seen.add(source['id'])
                        test = self.request(args)
                        self.assertEqual(len(test['trials']), u+256)
                        self.assertEqual(len(test['recipients']), count)
                        self.assertEqual(len(test['calibration_foils']), 16)
                        self.assertTrue(all(len(t['isi_s']) == len(t['source_ticks']) == 4 for t in test['trials']))
                        self.assertEqual([t['source_ticks'] for t in test['trials']],
                                         [t['source_ticks'] for t in source['phases'][0]['trials']])
                        historical = self.request(args, 'HistoricalReadout')
                        self.assertEqual(len(historical['trials']), 8)
                        self.assertEqual(historical['test_foil_sample_ids'], [])
                        cold = [self.request(args, 'ColdTargetReplay', cold_index=i) for i in range(u)]
                        requests += 2+len(cold)
                        self.assertEqual([row['first_ordinal'] for row in cold], list(range(u)))
                        self.assertTrue(all(len(row['trials']) == 1 and not row['test_foil_sample_ids'] for row in cold))
                        self.assertEqual([row['trials'][0]['sample_id'] for row in cold], [t['sample_id'] for t in test['targets']])
        self.assertEqual(len(seen), 400)
        self.assertEqual(requests, 1920)
        type(self).all_panels_tested = len(seen)
        type(self).phase_requests_tested = requests

    def test_binary64_isi_and_threshold_values_preserved(self):
        args = self.inputs(50)
        request = self.request(args)
        source = json.loads(args[0])
        self.assertEqual(request['trials'][0]['isi_s'], source['phases'][0]['trials'][0]['isi_s'])
        self.assertEqual([struct.pack('>d', x) for x in request['trials'][0]['isi_s']],
                         [struct.pack('>d', x) for x in source['phases'][0]['trials'][0]['isi_s']])
        self.assertEqual([r['threshold'] for r in request['recipients']], [.0035]*16)

    def test_other_receivers_positives_remain_distinct_from_common_Test_foils(self):
        request = self.request(self.inputs())
        self.assertEqual(len(request['targets']), 8)
        self.assertEqual(len(request['test_foil_sample_ids']), 256)
        self.assertTrue({row['sample_id'] for row in request['targets']}.isdisjoint(request['test_foil_sample_ids']))
        self.assertEqual(request['recipients'][0]['target_sample_id'], request['recipients'][8]['target_sample_id'])

    def test_rejects_reordered_missing_or_foreign_frozen_recipient(self):
        for change in ('reorder', 'missing', 'target'):
            args = list(self.inputs()); frozen = args[3]
            if change == 'reorder': frozen['recipients'].reverse()
            elif change == 'missing': frozen['recipients'].pop()
            else: frozen['recipients'][0]['target_sample_id'] = 'foreign'
            with self.assertRaises(ValueError): self.request(args)

    def test_rejects_foreign_source_or_incomplete_fingerprint(self):
        for change in ('source', 'hash', 'extra'):
            args = list(self.inputs()); frozen = args[3]
            if change == 'source': frozen['source_evaluation_record']['sha256'] = 'd'*64
            elif change == 'hash': frozen['bindings_sha256'] = ''
            else: frozen['runtime_execution_allowed'] = True
            with self.assertRaises(ValueError): self.request(args)

    def test_rejects_nonterminal_or_nonfinite_Cal_expectation(self):
        for value in ('Characterization', float('nan'), -1, True):
            args = list(self.inputs()); row = args[3]['recipients'][0]
            if type(value) is str: row['calibration_state'] = value
            else: row['threshold'] = value
            raw, panel, corpus, frozen = args
            with self.assertRaises(ValueError):
                n.build(raw, panel, corpus, json.dumps(frozen, allow_nan=True).encode(), 'IndependentTest')

    def test_diagnostic_Cal_states_never_become_Confirmed(self):
        for state in n.TERMINAL_CAL:
            args = list(self.inputs()); args[3]['recipients'][0]['calibration_state'] = state
            self.assertEqual(self.request(args)['recipients'][0]['calibration_state'], state)

    def test_requires_exactly_one_valid_fresh_cold_index(self):
        args = self.inputs()
        for index in (None, True, -1, 8, .5):
            with self.assertRaises(ValueError): self.request(args, 'ColdTargetReplay', cold_index=index)
        with self.assertRaises(ValueError): self.request(args, cold_index=0)
        with self.assertRaises(ValueError): self.request(args, 'Calibration')

    def test_rejects_Cal_packet_leak_even_with_new_source_record(self):
        raw, panel, corpus, frozen = self.inputs()
        source = json.loads(raw); cal = json.loads(corpus)['calibration_foils'][0]
        source['phases'][0]['trials'][-1]['isi_s'] = cal['isi_s']
        raw = e.canonical(source); frozen['source_evaluation_record'] = p.raw_record(raw)
        with self.assertRaises(ValueError): n.build(raw, panel, corpus, e.canonical(frozen), 'IndependentTest')

    def test_rejects_duplicate_JSON_and_has_only_closed_native_schema(self):
        args = self.inputs()
        with self.assertRaises(ValueError): n.build(args[0], args[1], args[2], b'{"kind":0,"kind":1}', 'IndependentTest')
        request = self.request(args)
        self.assertEqual(set(request), set(('kind','schema_version','run_id','frequency_hz','phase','first_ordinal',
            'targets','trials','calibration_foils','test_foil_sample_ids','recipients','freeze','limits')))
        self.assertNotIn('runtime_execution_allowed', request)


if __name__ == '__main__': unittest.main()
