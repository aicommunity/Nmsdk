"""Finite campaign safety contracts; synthetic states never authorize Native."""
from copy import deepcopy
from unittest.mock import Mock
import unittest

from Scripts.StructTrain.TimeLearner.dendr_finite_matrix_queue import Manager,fits,GIB,priority,primary_frequency


class MatrixQueueSafety(unittest.TestCase):
    def test_comparison_inventory_stays_complete_before_other_baselines(self):
        import os
        from pathlib import Path
        from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix
        from Scripts.StructTrain.TimeLearner.dendr_evaluation_lock import required_primary_conditions
        matrix=load_matrix(Path(os.environ['TIMELEARNER_DENDR2_SDK']));ordered=sorted(matrix,key=priority)
        self.assertEqual(len(ordered),640)
        self.assertEqual({c['id'] for c in ordered[:160]},set(required_primary_conditions(matrix)))
        first=[c for c in ordered[:160] if primary_frequency(c)==2000]
        self.assertEqual(len(first),80)
        self.assertEqual(ordered[:80],first)
        self.assertEqual({c['nominal_span_ms'] for c in first},{25,50,100,200,480})

    def test_variants_keep_declared_order_within_the_same_cell(self):
        base=dict(id='cell',receiver_capacity_f=1e-9,nominal_span_ms=50,method='branch',normalization='ns',
            initial_state=dict(kind='canonical'),training=dict(physical_packet_limit=2048))
        conditions=[dict(base,id='cell_'+v,variant=v) for v in ('F5','F1','F','B')]
        self.assertEqual([c['variant'] for c in sorted(conditions,key=priority)],['B','F','F1','F5'])

    def manager(self,answers):
        m=object.__new__(Manager);m.remote=Mock(side_effect=answers);m.event=Mock();m.submit=Mock();m.finish_source=Mock();m.train_frequency_admitted=Mock(return_value=True)
        return m

    def descriptor(self):
        return dict(job_id='fixture',worker_host='Elder',phase='Train',frequency_hz=2000,state='known',submitted={})

    def test_Test_intent_is_not_counted_as_another_Train(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            root=Path(directory);intents=root/'runs/study-control/evaluation-intents'
            intents.mkdir(parents=True);incoming=root/'incoming/test-case';incoming.mkdir(parents=True)
            (intents/'case-Test.json').write_text(json.dumps(dict(job_id='test-case')))
            (incoming/'request.json').write_text(json.dumps(dict(kind='dendr_timelearner2_locked_condition_Test')))
            m=object.__new__(Manager);m.root=root;m.jobs={};m.describe=Mock()
            m.discover();m.describe.assert_not_called();self.assertEqual(m.jobs,{})

    def test_missing_submitted_handle_is_not_automatically_restarted(self):
        m=self.manager([dict(state='not_started')]);d=self.descriptor();d['submitted']['run']=True
        m.advance(d);self.assertEqual(d['state'],'failed');m.submit.assert_not_called()

    def test_explicit_resource_refusal_is_persisted_before_submit_returns(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            m=object.__new__(Manager);m.output=Path(directory);m.event=Mock()
            m.remote=Mock(return_value=dict(state='deferred_resources'));d=self.descriptor();observed=[]
            m.save=lambda:observed.append(dict(d['submitted']))
            m.submit(d,True)
            self.assertEqual(observed,[dict(preflight=True),dict(preflight=False)])
            self.assertEqual(d['last_submission_state'],'deferred_resources')

    def test_live_native_after_controller_loss_remains_a_verified_wait(self):
        m=self.manager([dict(state='native_live_without_controller',native_groups=[dict(unit='actual-handle')])]);d=self.descriptor()
        m.advance(d);self.assertEqual(d['state'],'live');m.submit.assert_not_called();m.finish_source.assert_not_called()

    def test_live_preflight_cannot_start_the_scientific_phase(self):
        m=self.manager([dict(state='not_started'),dict(state='live')]);d=self.descriptor();d['submitted']['preflight']=True
        m.advance(d);self.assertEqual(d['state'],'preflight_live');m.submit.assert_not_called()

    def test_qualification_cannot_submit_any_unstarted_request(self):
        m=self.manager([dict(state='not_started')]);m.advance(self.descriptor(),allow_submission=False)
        m.submit.assert_not_called();self.assertEqual(m.remote.call_count,1)

    def test_valid_negative_train_requires_Cal_and_only_its_declared_cold_control(self):
        m=object.__new__(Manager);c=dict(id='cell',receiver_capacity_f=1e-9);m.matrix=[c]
        result=dict(scientific_trains=1,source_snapshot={},study_converged=False,frequency_control_20000_eligible=True)
        d=dict(job_id='fixture',phase='Train',key='cell-f2000',condition_id='cell',frequency_hz=2000,state='complete',result=result)
        m.jobs={'fixture':d};primaries,controls,cals=m.pending()
        self.assertEqual(primaries,[]);self.assertEqual(controls,[d]);self.assertEqual(cals,[d])
        m.jobs['control']=dict(d,job_id='control',key='cell-f20000',frequency_hz=20000,state='known')
        self.assertEqual(m.pending()[1],[])

    def test_technical_failure_does_not_authorize_frequency_promotion(self):
        m=object.__new__(Manager);m.matrix=[dict(id='cell',receiver_capacity_f=1e-9)]
        m.jobs={'failure':dict(job_id='failure',phase='Train',key='cell-f2000',state='failed')}
        self.assertEqual(m.pending(),([],[],[]))

    def test_slot_availability_does_not_replace_memory_disk_and_OS_floors(self):
        need=dict(memory=24*GIB,disk=96*GIB,primary=GIB)
        s=dict(main_available=dict(slots=1,memory_bytes=32*GIB,disk_bytes=96*GIB),
            primary_available=dict(disk_bytes=GIB),actual_available_memory=25*GIB,
            actual_local_free=160*GIB,actual_primary_free=65*GIB)
        self.assertTrue(fits(s,'M40',need))
        for field in ('actual_available_memory','actual_local_free','actual_primary_free'):
            changed=deepcopy(s);changed[field]-=1;self.assertFalse(fits(changed,'M40',need))
        changed=deepcopy(s);changed['main_available']['disk_bytes']-=1;self.assertFalse(fits(changed,'M40',need))


if __name__=='__main__':unittest.main()
