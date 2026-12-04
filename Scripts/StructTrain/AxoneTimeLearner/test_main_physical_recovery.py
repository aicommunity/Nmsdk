"""Finite mutation checks against the actual ten archived P4 outcomes on .15."""
import copy
import json
import unittest
from . import main_physical_recovery as p

class ObservedRecoveryDomain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=json.loads((p.DATA/p.READBACK/'result.json').read_bytes())['cases']
    def test_all_ten_actual_outcomes(self):
        self.assertEqual(tuple(r['case_id']for r in self.rows),p.IDS)
        for r in self.rows:p.validate_case(r)
    def reject(self,key,value,index=0):
        r=copy.deepcopy(self.rows[index]);r[key]=value
        with self.assertRaises((ValueError,KeyError)):p.validate_case(r)
    def test_reject_other_condition(self):self.reject('case_id','axone_span50_c25pf_ns_canonical_b128')
    def test_reject_native_promoted_to_success(self):self.reject('original_failure','')
    def test_reject_hidden_existing_archive(self):self.reject('missing_final_archive',False)
    def test_reject_changed_negative_state(self):self.reject('training_state','Exact')
    def test_reject_changed_positive_state(self):self.reject('training_state','InvalidObservation',4)
    def test_reject_relabelled_exact(self):self.reject('observed_exact',True)
    def test_reject_missing_window(self):self.reject('saved_windows',13,4)
    def test_reject_unobserved_bank_edit(self):
        r=copy.deepcopy(self.rows[4]);r['final_parameters'][0]['synapses']=2
        with self.assertRaises(ValueError):p.validate_case(r)
    def test_reject_changed_delay(self):
        r=copy.deepcopy(self.rows[4]);r['final_parameters'][0]['delay_ticks']+=1
        with self.assertRaises(ValueError):p.validate_case(r)

if __name__=='__main__':unittest.main()
