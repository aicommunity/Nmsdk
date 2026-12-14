"""Exercise all 640 real declarations against the production Native codec."""
from collections import Counter
import json
import os
from pathlib import Path
import unittest
from copy import deepcopy

from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix,concrete_job,PREFIX
from Scripts.StructTrain.TimeLearner.dendr_configuration import native_job
from Scripts.StructTrain.TimeLearner.dendr_frequency import require_same_physical_corpus
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


class MatrixRequests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sdk=Path(os.environ['TIMELEARNER_DENDR2_SDK']);cls.rows=load_matrix(cls.sdk)
        cls.corpora={};cls.profiles={}
        p=Path(os.environ['TIMELEARNER_DENDR2_PROFILE_ROOT'])
        for method in ('classic','branch'):
            for norm in ('ns','rs'):
                for cap in ('1000','25'):
                    key=method+'-'+norm+'-c'+cap
                    cls.profiles[(method,norm,cap)]=tuple(json.loads((p/(key+'-'+n+'.json')).read_bytes())
                        for n in ('kernel','archive'))
        for span in (25,50,100,200,480):
            for f in (2000,20000):cls.corpora[(span,f)]=json.loads((cls.sdk/PREFIX/'measured-corpus-v1'/f'span{span}-f{f}.json').read_bytes())

    def inputs(self,r,f=None):
        cap='1000' if r['receiver_capacity_f']==1e-9 else '25';f=f or (2000 if cap=='1000' else 20000)
        kernel,archive=self.profiles[(r['method'],r['normalization'],cap)]
        return self.corpora[(r['nominal_span_ms'],f)],kernel,archive

    def test_all_640_primary_jobs_pass_production_declaration_validation(self):
        variants=Counter();budgets=Counter()
        for r in self.rows:
            with self.subTest(condition=r['id']):
                job=concrete_job(r,*self.inputs(r),'matrix-contract/'+r['id'])
                self.assertEqual(job['configuration']['model']['inputs'][-1],dict(attachment=1,synapses=1,resistance=86e6))
                self.assertNotIn('source_solo',job);self.assertNotIn('source_model_data',job)
                variants[r['variant']]+=1;budgets[r['training']['physical_packet_limit']]+=1
        self.assertEqual(variants,{'B':520,'F':40,'F1':40,'F5':40})
        self.assertEqual(budgets,{128:40,512:40,2048:560})

    def test_canonical_budgets_are_distinct_cold_searches_with_the_same_physics(self):
        rows=[r for r in self.rows if r['method']=='classic' and r['normalization']=='ns' and
            r['nominal_span_ms']==480 and r['receiver_capacity_f']==1e-9 and r['variant']=='B' and r['initial_state']['kind']=='canonical']
        jobs=[concrete_job(r,*self.inputs(r),'budget/'+r['id']) for r in rows]
        self.assertEqual(len(jobs),3)
        self.assertTrue(all(j['configuration']['model']==jobs[0]['configuration']['model'] for j in jobs))
        self.assertEqual(len({j['sha256'] for j in jobs}),3)
        self.assertEqual(len({j['configuration']['search']['maximum_probes'] for j in jobs}),3)

    def test_F1_F5_change_amplitude_tolerance_and_keep_the_same_frozen_timing(self):
        rows=[r for r in self.rows if r['method']=='branch' and r['normalization']=='rs' and
            r['nominal_span_ms']==50 and r['receiver_capacity_f']==25e-12 and r['variant']!='B']
        jobs={r['variant']:concrete_job(r,*self.inputs(r),'relative/'+r['id']) for r in rows}
        self.assertEqual(set(jobs),{'F','F1','F5'})
        reference=jobs['F']['configuration']
        for variant,relative in [('F',0.),('F1',.01),('F5',.05)]:
            c=jobs[variant]['configuration'];self.assertEqual(c['model'],reference['model'])
            self.assertEqual(c['search']['tolerances']['sync'],reference['search']['tolerances']['sync'])
            self.assertEqual(c['search']['tolerances']['amplitude_relative'],relative)
            self.assertEqual(c['search']['maximum_probes'],reference['search']['maximum_probes'])

    def test_every_1nF_cold_control_preserves_inputs_bounds_and_tolerances(self):
        for r in self.rows:
            if r['receiver_capacity_f']!=1e-9:continue
            with self.subTest(condition=r['id']):
                primary=concrete_job(r,*self.inputs(r),'primary/'+r['id'])
                control=native_job(r,*self.inputs(r,20000),'control/'+r['id'])
                a=dict(primary['configuration']['model']);b=dict(control['configuration']['model'])
                self.assertEqual(a.pop('frequency_hz'),2000);self.assertEqual(b.pop('frequency_hz'),20000)
                # The two admitted digital programs reproduce the same actual
                # coarse-grid pulses. Decimal program values can differ.
                a.pop('initial_isi');b.pop('initial_isi')
                equivalence=require_same_physical_corpus(self.inputs(r)[0],self.inputs(r,20000)[0])
                self.assertEqual(equivalence['patterns'],280)
                self.assertEqual(a,b);self.assertEqual(primary['configuration']['search'],control['configuration']['search'])

    def test_changed_actual_pulse_or_width_is_rejected_despite_matching_pattern_ids(self):
        left=self.corpora[(25,2000)]
        for field in ('expected_source_ticks','expected_rising_edge_ticks','expected_pulse_high_sample_counts'):
            right=deepcopy(self.corpora[(25,20000)]);right['patterns'][0][field][1]+=1
            with self.assertRaisesRegex(EvidenceError,'measured_pulse_changed'):
                require_same_physical_corpus(left,right)


if __name__=='__main__':unittest.main()
