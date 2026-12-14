import copy
import json
import os
from pathlib import Path
import unittest

import p8_common_input_panels as p
import p8_joint_calibration as c


class JointCalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ['AXONE_READER_SOURCE_ROOT'])/'Bin'
        cls.raws={s:(cls.root/p.corpus_path(s)).read_bytes() for s in p.SPANS}

    def panel(self,span=25,n=16,policy=p.POLICIES[1],offset=0):
        raw=(self.root/(p.PANEL_BASE+p.identifier(span,n,policy,offset)+'.json')).read_bytes()
        return raw,self.raws[span]

    def test_all_400_real_panels(self):
        counts=[]
        for s in p.SPANS:
            for n in p.RECIPIENTS:
                for policy in p.POLICIES:
                    for o in range(8):
                        raw,corpus=self.panel(s,n,policy,o);v=c.build(raw,corpus);c.validate(v,raw,corpus)
                        self.assertEqual(len(v['recipients']),n);self.assertEqual(len(v['trials']),v['unique_target_classes']+16)
                        self.assertFalse(v['runtime_execution_allowed']);counts.append(v['id'])
        self.assertEqual(len(counts),400);self.assertEqual(len(set(counts)),400)

    def test_other_receivers_target_excluded_from_primary(self):
        v=c.build(*self.panel());primary=v['recipients'][0]['primary_trial_indices']
        self.assertEqual(primary,[0]+list(range(8,24)));self.assertNotIn(1,primary)
        self.assertEqual(v['trials'][1]['receiver_labels']['R01'],'foil')
        self.assertEqual(v['trials'][1]['receiver_labels']['R02'],'target')

    def test_sixteen_cyclic_have_eight_targets(self):
        v=c.build(*self.panel());self.assertEqual(v['unique_target_classes'],8)
        self.assertEqual(v['recipients'][0]['primary_trial_indices'],v['recipients'][8]['primary_trial_indices'])

    def test_same_target_has_seventeen_global_rows(self):
        v=c.build(*self.panel(policy=p.POLICIES[0]));self.assertEqual(len(v['trials']),17)
        self.assertEqual(v['maximum_global_presentations'],51)
        self.assertTrue(all(r['primary_trial_indices']==list(range(17)) for r in v['recipients']))

    def test_exact_p6_source_rows_preserved(self):
        raw,corpus=self.panel(480);v=c.build(raw,corpus);original=json.loads(corpus)
        expected=original['historical_matrix']+original['calibration_foils']
        self.assertEqual([t['original_row'] for t in v['trials']],expected)
        self.assertEqual([t['isi_s'] for t in v['trials']],[r['isi_s'] for r in expected])
        self.assertEqual([t['source_ticks'] for t in v['trials']],[r['expected_source_ticks'] for r in expected])

    def test_three_complete_global_passes_reserved(self):
        v=c.build(*self.panel());self.assertEqual(v['maximum_global_presentations'],72)
        self.assertEqual(v['maximum_root_samples'],72*30001)
        self.assertTrue(all(r['maximum_primary_presentations']==51 for r in v['recipients']))

    def test_Test_foils_unavailable(self):
        raw,corpus=self.panel();v=c.build(raw,corpus)
        test={r['id'] for r in json.loads(corpus)['independent_test_foils']}
        self.assertTrue(test.isdisjoint(t['sample_id'] for t in v['trials']))
        self.assertFalse(v['acquisition']['independent_Test_rows_available'])

    def test_changed_projection_refused(self):
        raw,corpus=self.panel();v=c.build(raw,corpus);v['recipients'][0]['primary_trial_indices'].insert(1,1)
        with self.assertRaises(ValueError):c.validate(v,raw,corpus)

    def test_changed_threshold_units_refused(self):
        raw,corpus=self.panel();v=c.build(raw,corpus);v['threshold_units']='volts'
        with self.assertRaises(ValueError):c.validate(v,raw,corpus)

    def test_enabled_runtime_refused(self):
        raw,corpus=self.panel();v=c.build(raw,corpus);v['runtime_execution_allowed']=True
        with self.assertRaises(ValueError):c.validate(v,raw,corpus)

    def test_changed_Cal_source_refused(self):
        raw,corpus=self.panel();value=json.loads(corpus);value['calibration_foils'][0]['isi_s'][1]+=.00005
        with self.assertRaises(ValueError):c.build(raw,p.canonical(value))

    def test_router_refused(self):
        raw,corpus=self.panel();value=json.loads(raw);value['source']['pulse_ordinal_routing']=True
        with self.assertRaises(ValueError):c.build(p.canonical(value),corpus)

    def test_store_before_advance_and_hash_check_required(self):
        v=c.build(*self.panel());a=v['acquisition']
        self.assertTrue(a['full_joint_window_must_be_persisted_before_phase_advance'])
        self.assertTrue(a['stored_observation_sha256_must_match_before_projection'])
        self.assertEqual(a['retained_complete_matrices_at_once'],1)

    def test_deterministic_generation(self):
        raw,corpus=self.panel(50,4);self.assertEqual(p.canonical(c.build(raw,corpus)),p.canonical(c.build(raw,corpus)))


if __name__=='__main__':unittest.main()
