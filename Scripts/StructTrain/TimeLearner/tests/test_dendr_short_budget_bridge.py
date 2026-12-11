"""Finite Native-admission boundaries; no model, SDK or scientific DATA calls."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from Scripts.StructTrain.TimeLearner import dendr_short_condition_bridge as bridge
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def condition(identity=bridge.BACKFILL_CONDITION):
    return dict(id=identity,method='classic',normalization='ns',receiver_capacity_f=1e-9,
        nominal_span_ms=25,variant='B',initial_state=dict(kind='canonical'),
        training=dict(physical_packet_limit=bridge.CONDITION_BUDGETS[identity],
                      reserved_final_and_restore_presentations=0))


def pilot():
    return dict(kind='dendr_timelearner2_resource_pilot_result',execution='completed',validity='valid',
        scientific_trains=1,condition_id=bridge.PILOT,frequency_hz=2000,
        publication=dict(packing=dict(verification=dict(all_original_bytes_verified=True,
            expanded_bytes=200000000,archive_bytes=100000000,files=10)),
            restoration=dict(source_archive_modified=False,archive_members_verified=10),
            references={'bundle/bundle.json':dict(bytes=100)}),
        native_resources=[dict(phase='train',usage=dict(kind='timelearner_closed_cgroup_resource_usage',
            schema_version=2,includes_observer=True,observer_kept_cgroup_alive=True,
            control_group='/owned',collector_control_group='/owned',
            kernel_values={'memory.events':'oom 0\noom_kill 0\n','memory.peak':str(bridge.GIB)}))],
        controller_resources={'memory.peak':str(bridge.GIB//2)},working_disk_peak_observed_bytes=300000000)


class ShortBudgetBridge(unittest.TestCase):
    def test_two_named_Rs_budgets_use_their_own_pilot_and_four_GiB(self):
        for identity in bridge.RS_CONDITIONS:
            c=condition(identity);c['normalization']='rs'
            p=pilot();p['condition_id']=bridge.PILOT.replace('_ns_','_rs_')
            with patch.object(bridge,'resolve',return_value=Path('pilot.json')),patch.object(bridge,'load',return_value=p):
                value=bridge.admission(None,{},c,compact=True)
                self.assertEqual(value['native_memory_bytes'],2*bridge.GIB)
                self.assertEqual(value['worker_memory_bytes'],4*bridge.GIB)
            with patch.object(bridge,'resolve',return_value=Path('pilot.json')),patch.object(bridge,'load',return_value=pilot()):
                with self.assertRaises(EvidenceError):bridge.admission(None,{},c,compact=True)

    def test_compact_profile_is_measured_and_only_admits_named_B512(self):
        with patch.object(bridge,'resolve',return_value=Path('pilot.json')),patch.object(bridge,'load',return_value=pilot()):
            value=bridge.admission(None,{},condition(),compact=True)
            self.assertEqual(value['native_memory_bytes'],3*bridge.GIB)
            self.assertEqual(value['worker_memory_bytes'],5*bridge.GIB)
            with self.assertRaises(EvidenceError):bridge.admission(None,{},condition(bridge.CONDITION),compact=True)

    def test_compact_profile_refuses_peak_without_fifty_percent_headroom(self):
        p=pilot();p['native_resources'][0]['usage']['kernel_values']['memory.peak']=str(3*bridge.GIB)
        with patch.object(bridge,'resolve',return_value=Path('pilot.json')),patch.object(bridge,'load',return_value=p):
            with self.assertRaises(EvidenceError):bridge.admission(None,{},condition(),compact=True)

    def admit(self,c,p=None):
        with patch.object(bridge,'resolve',return_value=Path('retained-pilot.json')), \
             patch.object(bridge,'load',return_value=pilot() if p is None else p):
            return bridge.admission(None,{'retained':'pilot'},c)

    def test_B128_and_B512_keep_exactly_the_same_measured_resource_profile(self):
        old=self.admit(condition(bridge.CONDITION));new=self.admit(condition())
        self.assertEqual(old.pop('condition_id'),bridge.CONDITION)
        self.assertEqual(new.pop('condition_id'),bridge.BACKFILL_CONDITION)
        self.assertEqual(old,new)
        self.assertEqual(new['native_memory_bytes'],8*bridge.GIB)
        self.assertEqual(new['controller_memory_during_native_bytes'],2*bridge.GIB)
        self.assertEqual(new['worker_memory_bytes'],10*bridge.GIB)
        self.assertFalse(new['mass_series_admitted'])

    def test_unrelated_conditions_and_ID_budget_mismatch_are_not_admitted(self):
        changes=[dict(nominal_span_ms=50),dict(method='branch'),dict(normalization='rs'),
            dict(receiver_capacity_f=25e-12),dict(variant='F'),dict(initial_state=dict(kind='heterogeneous')),
            dict(training=dict(physical_packet_limit=2048,reserved_final_and_restore_presentations=0)),
            dict(training=dict(physical_packet_limit=512,reserved_final_and_restore_presentations=60)),
            dict(id=bridge.CONDITION),dict(id='unlisted-condition')]
        for change in changes:
            with self.subTest(change=change),self.assertRaises(EvidenceError):
                c=condition();c.update(change);self.admit(c)

    def test_unbound_or_OOM_measurements_never_admit_Native(self):
        for field,value in [('includes_observer',False),('collector_control_group','/foreign')]:
            p=pilot();p['native_resources'][0]['usage'][field]=value
            with self.subTest(field=field),self.assertRaises(EvidenceError):self.admit(condition(),p)
        p=pilot();p['native_resources'][0]['usage']['kernel_values']['memory.events']='oom 1\noom_kill 1\n'
        with self.assertRaises(EvidenceError):self.admit(condition(),p)

    def test_native_peak_plus_reserve_cannot_be_hidden_by_the_small_profile(self):
        p=pilot();p['native_resources'][0]['usage']['kernel_values']['memory.peak']=str(6*bridge.GIB)
        with self.assertRaises(EvidenceError):self.admit(condition(),p)

    def test_controller_peak_plus_reserve_cannot_be_hidden(self):
        p=pilot();p['controller_resources']['memory.peak']=str(2*bridge.GIB)
        with self.assertRaises(EvidenceError):self.admit(condition(),p)

    def test_source_pilot_must_be_the_restored_exact_profile(self):
        for change in ('wrong_condition','modified_archive'):
            p=pilot()
            if change=='wrong_condition':p['condition_id']='another-profile'
            else:p['publication']['restoration']['source_archive_modified']=True
            with self.subTest(change=change),self.assertRaises(EvidenceError):self.admit(condition(),p)

    def test_existing_scientific_or_dispatch_binding_is_preserved_without_staging(self):
        for folder,status in [('scientific-intents','existing_scientific_intent_preserved'),
                              ('dispatch-intents','existing_dispatch_preserved')]:
            with self.subTest(folder=folder),TemporaryDirectory() as temporary:
                root=Path(temporary);target=root/'runs/study-control'/folder
                target.mkdir(parents=True);(target/(bridge.BACKFILL_CONDITION+'-f2000.json')).write_text(
                    json.dumps(dict(job_id='existing-owned-attempt')))
                context=Mock();context.checked.return_value=root
                with patch('Scripts.StructTrain.TimeLearner.dendr_condition_requests.load_matrix',return_value=[condition()]):
                    result=bridge.stage(root/'not-read-sdk',context,'backfill-contract',condition_id=bridge.BACKFILL_CONDITION)
                self.assertEqual(result['status'],status)
                self.assertEqual(result['scientific_trains_launched'],0)
                self.assertFalse((root/'incoming').exists())


if __name__=='__main__':unittest.main()
