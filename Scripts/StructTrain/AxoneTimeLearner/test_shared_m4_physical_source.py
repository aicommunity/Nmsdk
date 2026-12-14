"""Source-only tests against the exact published historical input corpus."""
import copy,json,os,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import shared_m4_physical_source as s
SOURCE=Path(os.environ['AXONE_READER_SOURCE_ROOT'])
def load(name):return(SOURCE/name).read_bytes()
class SharedM4Source(unittest.TestCase):
    def test_exact_eighty_factor_combinations_and_native_ids(self):
        files=s.files(load);self.assertEqual(len(files),81);index=json.loads(files[s.OUTPUT+'index.json']);self.assertEqual(index['condition_count'],80)
        self.assertEqual(len(set(index['expected_test_ids'])),80);self.assertEqual(index['expected_test_ids'],[s.PREFIX+i for i in s.ids()])
    def test_all_five_spans_retain_all_eight_original_packets_and_ticks(self):
        for span in s.SPANS:
            raw=load(s.corpus_path(span));original=json.loads(raw)
            c=s.condition(raw,span,'ns',2,'relative')
            for a,b in zip(original['historical_matrix'],c['trials']):self.assertEqual(a['isi_s'],b['isi_s']);self.assertEqual(a['expected_source_ticks'],b['source_ticks'])
            self.assertEqual(c['source_corpus_record'],s.record(s.corpus_path(span),raw))
    def test_generation_is_byte_repeatable_and_below_one_MiB(self):
        a=s.files(load);self.assertEqual(a,s.files(load));self.assertTrue(all(0<len(raw)<=1024**2 for raw in a.values()))
    def test_receiving_Ns_and_Rs_are_distinct_from_axonal_delays(self):
        raw=load(s.corpus_path(25));a=s.condition(raw,25,'ns',2,'relative');b=s.condition(raw,25,'rs',2,'relative')
        self.assertEqual(a['axon'],b['axon']);self.assertEqual([r['synapses']for r in a['receiving_banks']],[2,3,4,1])
        self.assertEqual([r['synapses']for r in b['receiving_banks']],[1,1,1,1]);self.assertEqual(a['receiving_banks'][-1],b['receiving_banks'][-1])
    def test_relative_and_uniform_controls_share_every_other_declared_factor(self):
        raw=load(s.corpus_path(480));a=s.condition(raw,480,'rs',16,'relative');b=s.condition(raw,480,'rs',16,'uniform')
        for c in(a,b):c.pop('id');c.pop('search_mode')
        self.assertEqual(a,b)
    def test_engineering_never_attests_training_classification_or_full_P8(self):
        c=s.condition(load(s.corpus_path(100)),100,'ns',8,'relative')
        for field in('private_training_performed','independent_Cal_Test_performed','classification_attested','full_P8_accepted','axonal_synapses_trained','independent_training_replicates'):self.assertIs(c[field],False)
    def test_complete_native_cost_includes_both_matrices_and_live_readout(self):
        c=s.condition(load(s.corpus_path(200)),200,'ns',4,'relative');self.assertEqual(c['search']['samples_per_calibration_pair'],2*8*30001)
        self.assertEqual(c['maximum_total_native_samples'],(2*2*8+8)*30001)
    def test_partial_or_boolean_recipient_counts_are_rejected(self):
        for count in(1,3,17,True):
            with self.assertRaises(ValueError):s.condition(load(s.corpus_path(25)),25,'ns',count,'relative')
    def test_unknown_mode_and_normalizer_are_rejected(self):
        for norm,mode in(('invented','relative'),('ns','invented')):
            with self.assertRaises(ValueError):s.condition(load(s.corpus_path(25)),25,norm,2,mode)
    def test_frequency_M_and_span_cannot_be_substituted(self):
        for field,value in(('frequency_hz',2000),('M',2),('nominal_span_ms',50)):
            raw=json.loads(load(s.corpus_path(25)));raw[field]=value
            with self.assertRaises(ValueError):s.corpus(s.encoded(raw),25)
    def test_one_ulp_isi_change_cannot_borrow_the_historical_decimal(self):
        import math
        raw=json.loads(load(s.corpus_path(25)));raw['historical_matrix'][1]['isi_s'][1]=math.nextafter(raw['historical_matrix'][1]['isi_s'][1],float('inf'))
        with self.assertRaises(ValueError):s.corpus(s.encoded(raw),25)
    def test_missing_duplicated_or_reordered_historical_rows_are_rejected(self):
        for variant in('missing','duplicate','order'):
            raw=json.loads(load(s.corpus_path(25)))
            if variant=='missing':raw['historical_matrix'].pop()
            elif variant=='duplicate':raw['historical_matrix'][1]=copy.deepcopy(raw['historical_matrix'][0])
            else:raw['historical_matrix'].reverse()
            with self.assertRaises(ValueError):s.corpus(s.encoded(raw),25)
    def test_repeated_and_boolean_expected_ticks_are_rejected(self):
        for ticks in([11,11,261,511],[True,94,261,511]):
            raw=json.loads(load(s.corpus_path(25)));raw['historical_matrix'][1]['expected_source_ticks']=ticks
            with self.assertRaises(ValueError):s.corpus(s.encoded(raw),25)
    def test_full_source_packet_is_required_even_for_an_individual_branch(self):
        raw=json.loads(load(s.corpus_path(25)));raw['historical_matrix'][1]['isi_s']=raw['historical_matrix'][1]['isi_s'][:1]
        with self.assertRaises(ValueError):s.corpus(s.encoded(raw),25)
if __name__=='__main__':unittest.main()
