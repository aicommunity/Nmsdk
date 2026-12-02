"""Admission arithmetic/CLI and the real Linux ledger, without neural runs."""
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from ..linux_parallel_frozen_orders import aggregate_memory,declared_cadence,execution_waves,main,verify_closed_limits
from ..resource_reservations import Reservations,ReservationError

GIB=1024**3


class ParallelOrderAdmissionTest(unittest.TestCase):
    def limit_fixture(self,root):
        binding=dict(unit='owned.service',invocation_id='a'*32,control_group='/owned.service',
            request_sha256='b'*64,initial_main_pid=123)
        request=dict(unit=binding['unit'],sha256=binding['request_sha256'],memory_bytes=GIB,tasks=64)
        limits=dict(unit=binding['unit'],invocation_id=binding['invocation_id'],control_group=binding['control_group'],
            initial_members=[123],**{'memory.max':str(GIB),'memory.swap.max':'0','pids.max':'64'})
        (root/'request.json').write_text(json.dumps(request));(root/'limits-readback.json').write_text(json.dumps(limits))
        return binding,limits

    def test_closed_collected_unit_uses_its_bound_actual_kernel_readback(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);binding,_=self.limit_fixture(root)
            verify_closed_limits(root,dict(binding=binding,all_processes_closed=True,reason='bound_unit_and_group_absent'),GIB)

    def test_changed_limits_invocation_membership_and_missing_proof_are_rejected(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);binding,limits=self.limit_fixture(root)
            observed=dict(binding=binding,all_processes_closed=True,reason='bound_unit_and_group_absent')
            for change in [{'memory.max':'0'},{'memory.swap.max':'max'},{'pids.max':'128'},
                           {'invocation_id':'c'*32},{'control_group':'/other.service'},{'initial_members':[]}]:
                (root/'limits-readback.json').write_text(json.dumps({**limits,**change}))
                with self.subTest(change=change),self.assertRaises(ValueError):verify_closed_limits(root,observed,GIB)
            (root/'limits-readback.json').unlink()
            with self.assertRaises(FileNotFoundError):verify_closed_limits(root,observed,GIB)

    def test_live_or_different_observed_limit_cannot_use_collected_unit_recovery(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);binding,_=self.limit_fixture(root)
            for observed in [dict(binding=binding,all_processes_closed=False,reason='bound_unit_and_group_absent'),
                             dict(binding=binding,all_processes_closed=True,reason='unknown'),
                             dict(binding=binding,all_processes_closed=True,reason='bound_unit_and_group_absent',memory_max=2*GIB)]:
                with self.subTest(observed=observed),self.assertRaises(ValueError):verify_closed_limits(root,observed,GIB)

    def test_sibling_Native_and_worker_limits_are_both_charged(self):
        self.assertEqual(aggregate_memory(2,3*GIB,3*GIB,2*GIB),13*GIB)
        self.assertEqual(aggregate_memory(4,3*GIB,3*GIB,2*GIB),23*GIB)
        self.assertEqual(aggregate_memory(4,2*GIB,2*GIB,GIB),14*GIB)
        self.assertEqual(aggregate_memory(7,2*GIB,GIB,GIB),16*GIB)

    def test_explicit_cadence_preserves_historical_requests_and_rejects_silent_override(self):
        for version in (1,2):
            self.assertEqual(declared_cadence(dict(schema_version=version)),'short')
            with self.assertRaises(ValueError):declared_cadence(dict(schema_version=version,cadence='long'))
        for version in (3,4):
            for cadence in ('short','long'):
                self.assertEqual(declared_cadence(dict(schema_version=version,cadence=cadence)),cadence)
        for request in [dict(schema_version=3),dict(schema_version=True),dict(schema_version=5),
                        dict(schema_version=3,cadence=''),dict(schema_version=3,cadence=True)]:
            with self.assertRaises(ValueError):declared_cadence(request)

    def test_expansion_starts_after_a_complete_pair_without_repeating_cases(self):
        cases=['case-'+str(i)for i in range(16)]
        waves=execution_waves(cases,4)
        self.assertEqual(waves,[(2,cases[:2]),(4,cases[2:])])
        self.assertEqual([x for _,selected in waves for x in selected],cases)
        self.assertEqual(execution_waves(cases,1),[(1,cases[:1]),(1,cases[1:])])
        for ids,n in [([],4),(['same','same'],4),(cases,False),(cases,0)]:
            with self.assertRaises(ValueError):execution_waves(ids,n)

    def test_unbounded_and_bool_limits_are_refused(self):
        for n in (False,0,16,2.0):
            with self.subTest(n=n),self.assertRaises(ValueError):aggregate_memory(n,GIB,GIB,GIB)
        for bad in (True,0,256*1024**2-1,8*GIB+1,float('nan')):
            for index in range(3):
                values=[GIB]*3;values[index]=bad
                with self.subTest(value=bad,index=index),self.assertRaises(ValueError):aggregate_memory(2,*values)

    def test_controller_and_case_CLI_use_the_same_real_parser(self):
        module=importlib.import_module(main.__module__)
        with patch.object(module,'run')as run,patch.object(module,'case')as case:
            main(['/tmp/example-request.json']);run.assert_called_once_with(Path('/tmp/example-request.json'));case.assert_not_called()
        with patch.object(module,'run')as run,patch.object(module,'case')as case:
            main(['/tmp/example-request.json','--case','preserve-3'])
            case.assert_called_once_with(Path('/tmp/example-request.json'),'preserve-3');run.assert_not_called()


@unittest.skipUnless(sys.platform=='linux','actual Linux ledger/process identity required')
class ParallelOrderActualLedgerTest(unittest.TestCase):
    def test_one_real_batch_lease_excludes_legacy_and_records_total_memory(self):
        with tempfile.TemporaryDirectory(prefix='timelearner-parallel-admission-')as tmp:
            root=Path(tmp);pool=Reservations(root/'main.sqlite3',capacity=dict(slots=1,memory_bytes=16*GIB,disk_bytes=16*GIB))
            lease=pool.reserve('cohort-two',[dict(path=str(root/'outputs'),access='write')],
                demands=dict(slots=1,memory_bytes=aggregate_memory(2,3*GIB,3*GIB,2*GIB),disk_bytes=12*GIB))
            snapshot=pool.inspect();self.assertEqual(snapshot['reserved'],dict(slots=1,memory_bytes=13*GIB,disk_bytes=12*GIB))
            with self.assertRaisesRegex(ReservationError,'capacity_exhausted'):
                pool.reserve('legacy-next',[dict(path=str(root/'another-output'),access='write')],
                    demands=dict(slots=1,memory_bytes=GIB,disk_bytes=GIB))
            self.assertEqual(len(pool.inspect()['leases']),1)
            pool.release(lease['token'],note='Private admission fixture closed; no model executed')
            self.assertEqual(pool.inspect()['reserved'],dict(slots=0,memory_bytes=0,disk_bytes=0))

    def test_oversized_parallel_batch_is_refused_without_partial_admission(self):
        with tempfile.TemporaryDirectory(prefix='timelearner-parallel-admission-')as tmp:
            root=Path(tmp);pool=Reservations(root/'main.sqlite3',capacity=dict(slots=1,memory_bytes=16*GIB,disk_bytes=16*GIB))
            with self.assertRaisesRegex(ReservationError,'capacity_exhausted'):
                pool.reserve('cohort-four',[dict(path=str(root/'outputs'),access='write')],
                    demands=dict(slots=1,memory_bytes=aggregate_memory(4,3*GIB,3*GIB,2*GIB),disk_bytes=12*GIB))
            self.assertEqual(pool.inspect()['leases'],[])
