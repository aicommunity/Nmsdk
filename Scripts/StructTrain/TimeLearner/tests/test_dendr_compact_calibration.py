import unittest
from ..dendr_compact_calibration import measured,CONDITION,GIB
from ..native_evidence import EvidenceError
class CompactCalTest(unittest.TestCase):
    def values(self):
        previous=dict(condition_id=CONDITION,frequency_hz=2000,scientific_trains=1,full_source_join_verified=True,actual_model_revision='graph')
        terminal=dict(execution='completed',validity='valid',controller_resources={'memory.peak':str(GIB//2)},
            publication=dict(packing=dict(verification=dict(all_original_bytes_verified=True,files=1)),
                restoration=dict(source_archive_modified=False,archive_members_verified=1)))
        usage=dict(schema_version=2,includes_observer=True,observer_kept_cgroup_alive=True,control_group='/owned',collector_control_group='/owned',
            kernel_values={'memory.events':'oom 0\noom_kill 0','memory.peak':str(GIB//4)})
        result=dict(condition_id=CONDITION.replace('b512','b128'),frequency_hz=2000,physical_windows=17,
            threshold_proposal_status='nonseparable',original_Train_changed=False,selected_model_revision='graph',
            native_resources=[dict(usage=usage) for _ in range(3)])
        return previous,terminal,result,{}
    def test_exact_graph_admits_four_GiB_worker(self):
        self.assertEqual(measured(*self.values())['worker_memory_bytes'],4*GIB)
    def test_other_graph_is_not_admitted(self):
        p,t,r,ref=self.values();p['actual_model_revision']='other'
        with self.assertRaises(EvidenceError):measured(p,t,r,ref)
    def test_named_Rs_budgets_require_own_closed_baseline(self):
        for n in (128,512):
            p,t,r,ref=self.values();p['condition_id']=f'dtl2_classic_span25_c1000pf_rs_canonical_b{n}_b'
            with self.assertRaises(EvidenceError):measured(p,t,r,ref)
            r['condition_id']='dtl2_classic_span25_c1000pf_rs_canonical_b2048_b'
            self.assertEqual(measured(p,t,r,ref)['condition_id'],p['condition_id'])
    def test_native_or_parent_peak_requires_full_headroom(self):
        for parent in (False,True):
            p,t,r,ref=self.values()
            if parent:t['controller_resources']['memory.peak']=str(2*GIB)
            else:r['native_resources'][0]['usage']['kernel_values']['memory.peak']=str(2*GIB)
            with self.assertRaises(EvidenceError):measured(p,t,r,ref)
    def test_unrestored_or_OOM_baseline_fails_closed(self):
        for oom in (False,True):
            p,t,r,ref=self.values()
            if oom:r['native_resources'][0]['usage']['kernel_values']['memory.events']='oom 1\noom_kill 1'
            else:t['publication']['restoration']['source_archive_modified']=True
            with self.assertRaises(EvidenceError):measured(p,t,r,ref)
