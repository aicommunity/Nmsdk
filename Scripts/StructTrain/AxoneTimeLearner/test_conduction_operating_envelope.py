"""Server-only checks of the declared P1 matrix; no simulated conduction."""
from collections import Counter,defaultdict
from copy import deepcopy
import math
import os
from pathlib import Path
import socket
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import conduction_operating_envelope as e


class ConductionEnvelope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.root=Path(os.environ['AXONE_CONDUCTION_SOURCE_ROOT']).resolve(strict=True)
        cls.historical=e.sources(cls.root);cls.values=e.cases(cls.root)
    def row(self):return deepcopy(self.values[0])
    def test_exact_complete_unique_inventory(self):self.assertEqual(len(self.values),len({r['id'] for r in self.values}));self.assertEqual(len(self.values),468)
    def test_each_scientific_family_is_retained(self):
        self.assertEqual(Counter(r['family'] for r in self.values),{'historical_grid':90,'long_chain':30,'coarse_dense':24,'delay_range':288,'continuous_history':36})
    def test_actual_five_training_inputs_are_bitwise_retained(self):
        for r in self.values:
            if r['historical_span_ms'] is not None:e.validate(r,self.historical)
        self.assertEqual({r['historical_span_ms'] for r in self.values if r['family']=='historical_grid'},set(e.SPANS))
    def test_three_cold_repeats_have_identical_scientific_settings(self):
        groups=defaultdict(list)
        for row in self.values:groups[row['cold_repeat_group']].append(row)
        self.assertEqual(len(groups),156)
        for rows in groups.values():
            self.assertEqual({r['cold_repeat_index'] for r in rows},{0,1,2})
            projected=[{k:v for k,v in r.items() if k not in ('id','cold_repeat_index')} for r in rows]
            self.assertTrue(all(v==projected[0] for v in projected))
    def test_both_delay_carriers_cover_one_to_five_hundred_ms(self):
        for carrier in ('NAxoneDelay','NAxoneChainAndDelay'):
            rows=[r for r in self.values if r['family']=='delay_range' and r['carrier']==carrier]
            self.assertEqual(min(r['delay_s'] for r in rows),.001);self.assertEqual(max(r['delay_s'] for r in rows),.5)
            self.assertEqual({r['frequency_hz'] for r in rows},{2000,20000,40000})
    def test_long_chains_cover_each_historical_duration(self):
        rows=[r for r in self.values if r['family']=='long_chain'];self.assertEqual({r['segments'] for r in rows},{31})
        self.assertEqual({r['historical_span_ms'] for r in rows},set(e.SPANS))
    def test_continuous_sequences_contain_twelve_events_under_one_clock(self):
        for row in self.values:
            if row['family']=='continuous_history':
                self.assertEqual(len(row['source_isi_s']),12);self.assertEqual(row['source_isi_s'][4],.04);self.assertEqual(row['source_isi_s'][8],.04)
    def test_one_bit_input_change_is_refused(self):
        row=self.row();row['source_isi_s'][0]=math.nextafter(row['source_isi_s'][0],math.inf)
        with self.assertRaisesRegex(ValueError,'binary64_changed'):e.validate(row,self.historical)
    def test_boolean_clock_is_refused(self):
        row=self.row();row['frequency_hz']=True
        with self.assertRaisesRegex(ValueError,'clock_or_source'):e.validate(row,self.historical)
    def test_short_window_cannot_hide_a_late_response(self):
        row=self.row();row['window_s']=.01
        with self.assertRaisesRegex(ValueError,'full_window_tail'):e.validate(row,self.historical)
    def test_geometry_cannot_be_claimed_in_physical_distance_units(self):
        row=self.row();row['physiological_distance_assigned']=True
        with self.assertRaisesRegex(ValueError,'claim_scope'):e.validate(row,self.historical)
    def test_learning_is_outside_this_protocol(self):
        row=self.row();row['learning_allowed']=True
        with self.assertRaisesRegex(ValueError,'claim_scope'):e.validate(row,self.historical)
    def test_cold_repeats_cannot_be_relabelled_as_independent_random_trials(self):
        row=self.row();row['repeats_are_independent_random_trials']=True
        with self.assertRaisesRegex(ValueError,'repeat_semantics'):e.validate(row,self.historical)
    def test_input_overlap_is_not_a_carrier_failure(self):
        row=deepcopy(next(r for r in self.values if r['family']=='coarse_dense'))
        row['source_isi_s'][1]=.0001;row['expected_source_ticks']=e.ticks(row['source_isi_s'],row['frequency_hz'])
        with self.assertRaisesRegex(ValueError,'source_ticks_or_overlap'):e.validate(row,self.historical)
    def test_fixed_source_width_cannot_silently_change(self):
        row=self.row();row['source_pulse_width_s']=.002
        with self.assertRaisesRegex(ValueError,'source_settings'):e.validate(row,self.historical)
    def test_source_can_not_stop_before_the_observation_window(self):
        row=self.row();row['source_time_generation_s']=.01
        with self.assertRaisesRegex(ValueError,'source_settings'):e.validate(row,self.historical)


if __name__=='__main__':unittest.main()
