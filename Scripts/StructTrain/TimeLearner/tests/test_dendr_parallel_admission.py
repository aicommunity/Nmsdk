"""Prevent oversubmission and live-writer policy changes; no model calls."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from Scripts.StructTrain.TimeLearner.dendr_finite_matrix_queue import Manager, parallel_admission_ready, GIB
from Scripts.StructTrain.TimeLearner.dendr_parallel_capacity import capacity_policy, idle_blocker


class ParallelAdmission(unittest.TestCase):
    def setUp(self):
        self.d=dict(job_id='first',worker_host='M40',state='live')
        self.jobs={'first':self.d}
        self.resources=dict(held=[dict(job_id='dtl2-first',owner_status='identity_live')])

    def test_second_job_requires_actual_owned_live_reservation(self):
        self.assertTrue(parallel_admission_ready('M40',self.jobs,self.resources,{}))
        self.assertFalse(parallel_admission_ready('M40',self.jobs,dict(held=[]),{}))
        self.resources['held'][0]['owner_status']='identity_dead'
        self.assertFalse(parallel_admission_ready('M40',self.jobs,self.resources,{}))

    def test_preflight_queue_and_cleanup_block_another_binding(self):
        self.d['state']='known'
        self.assertFalse(parallel_admission_ready('M40',self.jobs,self.resources,{}))
        self.d['state']='live'
        self.assertFalse(parallel_admission_ready('M40',self.jobs,self.resources,{'M40':object()}))

    def test_two_pending_operations_are_the_initial_limit(self):
        self.jobs['second']=dict(self.d,job_id='second')
        self.resources['held'].append(dict(job_id='dtl2-second',owner_status='identity_live'))
        self.assertFalse(parallel_admission_ready('M40',self.jobs,self.resources,{}))
        self.jobs['second']['state']='complete'
        self.assertTrue(parallel_admission_ready('M40',self.jobs,self.resources,{}))

    def test_foreign_host_and_failed_attempts_do_not_block_idle_host(self):
        self.d['state']='failed'
        self.jobs['other']=dict(job_id='other',worker_host='Elder',state='known')
        self.assertTrue(parallel_admission_ready('M40',self.jobs,dict(held=[]),{}))

    def test_all_held_owners_including_dead_or_expired_block_resize(self):
        old,new=capacity_policy('M40')
        for owner in ('identity_live','identity_dead'):
            v=dict(capacity=old,leases=[dict(state='held',owner_status=owner,heartbeat_expired=True)])
            self.assertEqual(idle_blocker(v,old,new),'held_leases_preserved')

    def test_released_but_live_cached_writer_blocks_resize(self):
        old,new=capacity_policy('Worker4')
        v=dict(capacity=old,leases=[dict(state='released',owner_status='identity_live')])
        self.assertEqual(idle_blocker(v,old,new),'live_previous_writer_preserved')
        v['leases'][0]['owner_status']='identity_dead'
        self.assertIsNone(idle_blocker(v,old,new))

    def test_policy_is_idempotent_and_preserves_unrecognized_capacity(self):
        for host in ('Elder','M40','Jump12','Worker4'):
            old,new=capacity_policy(host)
            self.assertEqual(new['slots'],2)
            self.assertEqual(idle_blocker(dict(capacity=new,leases=[]),old,new),'already_configured')
            foreign=deepcopy(old);foreign['slots']=7
            self.assertEqual(idle_blocker(dict(capacity=foreign,leases=[]),old,new),'unrecognized_policy_preserved')

    def test_schedule_binds_second_Cal_only_with_full_phase_resources(self):
        for remaining,expected_calls in ((12*GIB,1),(12*GIB-1,0)):
            with self.subTest(memory=remaining), TemporaryDirectory() as directory:
                m=object.__new__(Manager);m.root=Path(directory);m.sdk=Path(directory)
                m.train_frequency_admitted=Mock(return_value=True)
                (m.root/'runs/study-control').mkdir(parents=True)
                m.primary=object();m.campaign='fixture';m.cleanup={};m.mass=object()
                m.jobs={'first':dict(job_id='first',worker_host='Elder',state='live')}
                ready=dict(job_id='source',frequency_hz=2000)
                m.pending=Mock(return_value=([],[],[ready]));m.event=Mock()
                new=dict(job_id='new',key='next-f2000')
                m.describe=Mock(return_value=new)
                resources=dict(main_available=dict(slots=1,memory_bytes=remaining,disk_bytes=80*GIB),
                    primary_available=dict(disk_bytes=112*GIB),actual_available_memory=28*GIB,
                    actual_local_free=200*GIB,actual_primary_free=200*GIB,
                    held=[dict(job_id='dtl2-first',owner_status='identity_live')])
                with patch('Scripts.StructTrain.TimeLearner.dendr_finite_matrix_queue.stage_Cal',
                           return_value=dict(status='prepared_not_launched',job_id='new')) as stage:
                    m.schedule({'Elder':resources})
                    self.assertEqual(stage.call_count,expected_calls)
                    if expected_calls:
                        self.assertTrue((m.root/'runs/study-control/Cal-dispatch-intents/next-f2000.json').is_file())


if __name__=='__main__':unittest.main()
