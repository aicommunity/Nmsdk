"""Admission failures that must never create duplicate scientific work."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import distributed_main_evaluation as d

def evidence(kind):return dict(kind=kind,bytes=100,sha256='a'*64,complete=True)
def original():return dict(kind='axone_main_evaluation_matrix_plan',group_count=26,condition_count=260,
    first_group_review_required=True,groups=[dict(ordinal=i,condition_ids=['case_'+str(i*10+j)for j in range(10)])for i in range(26)])
def state():return dict(first_group_review=evidence('closed_first_group_and_ten_independent_readers'),
    legacy_waiter_handoff=evidence('closed_idle_legacy_waiter_exclusive_handoff'),busy_nodes=[],
    groups={str(i):dict(status='not_started',claimed_condition_ids=[],execution_node=None)for i in range(1,26)})
def nodes():return {n:evidence('exact_runtime_single_and_ten_worker_acceptance')for n in d.NODES}

class Admission(unittest.TestCase):
    def setUp(self):self.o=original();self.p=d.declaration(self.o);self.s=state();self.n=nodes()
    def select(self):return d.select(self.p,self.o,self.s,self.n)
    def test_three_distinct_groups_without_changing_original(self):
        before=deepcopy(self.o);r=self.select()
        self.assertEqual([x['group_ordinal']for x in r],[1,2,3]);self.assertEqual(len({x['execution_node']for x in r}),3)
        self.assertTrue(all(x['execution_authorized']is False for x in r));self.assertEqual(self.o,before)
    def test_no_first_group_proposal(self):self.assertTrue(all(r['group_ordinal']>0 for r in self.select()))
    def test_incomplete_first_review_refuses_all(self):
        self.s['first_group_review']['complete']=False
        with self.assertRaises(ValueError):self.select()
    def test_boolean_review_is_not_evidence(self):
        self.s['first_group_review']=True
        with self.assertRaises(ValueError):self.select()
    def test_live_legacy_waiter_is_not_handoff(self):
        self.s['legacy_waiter_handoff']['kind']='idle_but_still_running'
        with self.assertRaises(ValueError):self.select()
    def test_partial_claim_not_reissued(self):
        self.s['groups']['1']['claimed_condition_ids']=['case_10']
        with self.assertRaises(ValueError):self.select()
    def test_unknown_node_refused(self):
        self.n['OTHER']=next(iter(self.n.values()))
        with self.assertRaises(ValueError):self.select()
    def test_unqualified_node_gets_no_work(self):
        del self.n['MINIPC'];self.assertNotIn('MINIPC',[r['execution_node']for r in self.select()])
    def test_busy_node_gets_no_work(self):
        self.s['busy_nodes']=['MINIPC'];self.assertNotIn('MINIPC',[r['execution_node']for r in self.select()])
    def test_failed_group_is_permanently_skipped(self):
        self.s['groups']['1']=dict(status='failed',claimed_condition_ids=['case_10'],execution_node='AQUA3060')
        self.assertNotIn(1,[r['group_ordinal']for r in self.select()])
    def test_indeterminate_owner_holds_node(self):
        self.s['groups']['1']=dict(status='indeterminate',claimed_condition_ids=['case_10'],execution_node='AQUA3060')
        self.s['busy_nodes']=['AQUA3060'];self.assertNotIn('AQUA3060',[r['execution_node']for r in self.select()])
    def test_unreported_live_node_refused(self):
        self.s['groups']['1']=dict(status='running',claimed_condition_ids=['case_10'],execution_node='AQUA3060')
        with self.assertRaises(ValueError):self.select()
    def test_duplicate_condition_in_plan_refused(self):
        self.o['groups'][2]['condition_ids'][0]=self.o['groups'][1]['condition_ids'][0]
        with self.assertRaises(ValueError):d.declaration(self.o)
    def test_runtime_changes_are_not_transport(self):
        self.p['runtime_fingerprint']='b'*64
        with self.assertRaises(ValueError):self.select()
    def test_execution_flag_cannot_be_promoted(self):
        self.p['runtime_execution_allowed']=True
        with self.assertRaises(ValueError):self.select()
    def test_sources_not_mutated_by_selection(self):
        before=deepcopy((self.p,self.s,self.n));self.select();self.assertEqual((self.p,self.s,self.n),before)

if __name__=='__main__':unittest.main()
