"""Real-corpus source/label separation, projection and contamination faults."""
import copy
import json
import math
import struct
import unittest
import p8_common_input_panels as p

CORPORA=None
BASE=None


class CommonP8Inputs(unittest.TestCase):
    def setUp(self):self.raw=CORPORA[25];self.panel=p.build(self.raw,25,16,p.POLICIES[1],0,corpus_bin_commit=BASE)
    def reject(self,change):
        value=copy.deepcopy(self.panel);change(value)
        with self.assertRaises((ValueError,KeyError)):p.validate(value,self.raw,corpus_bin_commit=BASE)
    def test_all_400_panels_and_360_distinct_input_rosters(self):
        values=p.configuration_set(lambda name:CORPORA[int(name.split('span')[-1].split('_')[0])],corpus_bin_commit=BASE)
        self.assertEqual(len(values),400)
        seen=set()
        for raw in values.values():
            value=json.loads(raw);p.validate(value,CORPORA[value['span_ms']],corpus_bin_commit=BASE);seen.add(value['input_roster_fingerprint_sha256'])
        self.assertEqual(len(seen),360)
    def test_single_receiver_retains_p6_maximum_counts(self):
        value=p.build(self.raw,25,1,p.POLICIES[1],0,corpus_bin_commit=BASE)
        self.assertEqual(value['phases']['calibration']['maximum_global_windows'],51)
        self.assertEqual(value['phases']['independent_test']['global_windows'],257)
        self.assertEqual(value['evaluation']['maximum_complete_global_windows'],317)
    def test_sixteen_receivers_are_eight_target_classes(self):
        self.assertEqual(self.panel['receiver_count'],16);self.assertEqual(self.panel['unique_target_classes'],8)
        self.assertEqual(self.panel['evaluation']['maximum_complete_global_windows'],352)
    def test_old_legacy_foil_role_can_be_positive_for_another_receiver(self):
        corpus=json.loads(self.raw);row=corpus['historical_matrix'][1]
        self.assertEqual(row['role'],'legacy_foil');self.assertTrue(p.expected_label(self.panel,self.raw,'R02',row))
        self.assertFalse(p.expected_label(self.panel,self.raw,'R01',row))
    def test_all_cal_test_foils_remain_negative_for_all_targets(self):
        table=p.label_table(self.panel,self.raw);corpus=json.loads(self.raw)
        for labels in table.values():
            self.assertEqual(sum(labels.values()),1)
            self.assertTrue(all(not labels[row['id']] for group in ('calibration_foils','independent_test_foils') for row in corpus[group]))
    def test_private_training_contains_only_selected_whole_packet(self):
        for r in self.panel['receivers']:
            rows=p.rows_for_phase(self.panel,self.raw,'private_training',receiver_id=r['id'])
            self.assertEqual(rows,[json.loads(self.raw)['historical_matrix'][r['target_historical_index']]])
    def test_projection_uses_own_target_and_same_original_foils(self):
        for phase,field,count in (('calibration','calibration_foil_pool_range',16),('independent_test','test_foil_pool_range',256)):
            rows=p.rows_for_phase(self.panel,self.raw,phase)
            for r in self.panel['receivers']:
                a,b=r[field];projection=[rows[r['selected_target_pool_index']],*rows[a:b]]
                self.assertEqual(len(projection),count+1)
                labels=p.label_table(self.panel,self.raw)[r['id']]
                self.assertEqual([labels[row['id']] for row in projection],[True]+[False]*count)
    def test_float_bits_decimal_strings_and_ticks_are_not_resampled(self):
        for span,raw in CORPORA.items():
            value=p.build(raw,span,8,p.POLICIES[1],3,corpus_bin_commit=BASE);corpus=json.loads(raw)
            all_rows={row['id']:row for group in ('historical_matrix','calibration_foils','independent_test_foils') for row in corpus[group]}
            for phase in ('shared_training_probe','calibration','independent_test','historical_readout','cold_target_replay'):
                for row in p.rows_for_phase(value,raw,phase):
                    original=all_rows[row['id']];self.assertEqual(row,original)
                    self.assertEqual([struct.pack('!d',x) for x in row['isi_s']],[struct.pack('!d',x) for x in original['isi_s']])
    def test_sub_tick_float_change_is_rejected_by_exact_corpus_record(self):
        corpus=json.loads(self.raw);corpus['historical_matrix'][1]['isi_s'][1]=math.nextafter(corpus['historical_matrix'][1]['isi_s'][1],math.inf)
        with self.assertRaises(ValueError):p.validate(self.panel,p.canonical(corpus),corpus_bin_commit=BASE)
    def test_partial_test_pool_is_rejected(self):
        corpus=json.loads(self.raw);corpus['independent_test_foils'].pop()
        with self.assertRaises(ValueError):p.load_corpus(p.canonical(corpus),25)
    def test_cal_test_contamination_is_rejected_even_with_different_ids(self):
        corpus=json.loads(self.raw);clone=copy.deepcopy(corpus['calibration_foils'][0]);clone['id']='different_test_id';corpus['independent_test_foils'][0]=clone
        with self.assertRaises(ValueError):p.load_corpus(p.canonical(corpus),25)
    def test_historical_pattern_in_calibration_foils_is_rejected(self):
        corpus=json.loads(self.raw);clone=copy.deepcopy(corpus['historical_matrix'][7]);clone['id']='pretended_cal_foil';corpus['calibration_foils'][0]=clone
        with self.assertRaises(ValueError):p.load_corpus(p.canonical(corpus),25)
    def test_hidden_historical_reordering_is_rejected(self):
        corpus=json.loads(self.raw);corpus['historical_matrix'][1:3]=list(reversed(corpus['historical_matrix'][1:3]))
        with self.assertRaises(ValueError):p.load_corpus(p.canonical(corpus),25)
    def test_ordinal_router_cannot_be_enabled(self):self.reject(lambda v:v['source'].update(pulse_ordinal_routing=True))
    def test_source_only_panel_cannot_enable_runtime(self):self.reject(lambda v:v.update(runtime_execution_allowed=True))
    def test_threshold_freeze_cannot_be_removed(self):self.reject(lambda v:v['phases']['independent_test'].update(model_and_threshold_freeze_required=False))
    def test_other_receivers_positives_cannot_enter_calibration_selection(self):
        self.reject(lambda v:v['receivers'][0].update(calibration_foil_pool_range=[0,24]))
    def test_unknown_receiver_and_forged_row_are_rejected(self):
        with self.assertRaises(ValueError):p.rows_for_phase(self.panel,self.raw,'private_training',receiver_id='missing')
        row=copy.deepcopy(json.loads(self.raw)['historical_matrix'][0]);row['isi_s'][0]*=2
        with self.assertRaises(ValueError):p.expected_label(self.panel,self.raw,'R01',row)
    def test_boolean_count_and_out_of_range_offset_are_rejected(self):
        for count,offset in ((True,0),(3,0),(2,8)):
            with self.assertRaises(ValueError):p.build(self.raw,25,count,p.POLICIES[1],offset,corpus_bin_commit=BASE)
    def test_returned_packet_mutation_does_not_change_frozen_inputs(self):
        original=self.raw;rows=p.rows_for_phase(self.panel,self.raw,'shared_training_probe');rows[0]['isi_s'][0]=9
        self.assertEqual(self.raw,original);self.assertNotEqual(rows[0],p.rows_for_phase(self.panel,self.raw,'shared_training_probe')[0])
