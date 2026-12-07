"""Admission arithmetic/CLI and the real Linux ledger, without neural runs."""
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from ..linux_parallel_frozen_orders import aggregate_memory,declared_cadence,execution_waves,main,verify_closed_limits,verify_source_design_gate
from ..resource_reservations import Reservations,ReservationError
from ..runtime import file_record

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
        for version in (3,4,5):
            for cadence in ('short','long'):
                self.assertEqual(declared_cadence(dict(schema_version=version,cadence=cadence)),cadence)
        for request in [dict(schema_version=3),dict(schema_version=True),dict(schema_version=6),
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


class ParallelRuntimeTransitionBindingTest(unittest.TestCase):
    """File-bound control metadata; no synthetic neural-execution claim."""
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(prefix='timelearner-runtime-transition-');self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name);self.gate=self.root/'gate';self.gate.mkdir()
        source=self.root/'source';current=self.root/'baseline'
        for p in (source,current):(p/'native').mkdir(parents=True)
        def write(p,v):
            p.write_text(json.dumps(v),encoding='utf8');return file_record(p)
        self.write=write
        before=dict(executable=dict(sha256='unchanged-native'),app_ini=dict(sha256='unchanged-config'),
            source_closure=dict(root='unchanged-source'),resolved_libraries=[dict(sha256='old-dependency')],
            runtime_identity=dict(dependencies='old'),runtime_fingerprint='old')
        self.after={**before,'resolved_libraries':[dict(sha256='new-dependency')],
            'runtime_identity':dict(dependencies='new'),'runtime_fingerprint':'new'}
        old=write(self.root/'old-runtime.json',before);new=write(self.root/'runtime.json',self.after)
        self.old=dict(runtime=old)
        source_manifest=write(source/'run-manifest.json',dict(role='binding-fixture-not-a-neural-run'))
        baseline_manifest=write(current/'run-manifest.json',dict(role='binding-fixture-not-a-neural-run'))
        self.q=dict(schema_version=5,runtime=new,source_manifest=source_manifest,model=dict(sha256='same-model'),
            model_revision='same-model',threshold=.018,sdk_source=str(self.root/'sdk'))
        self.request=dict(kind='timelearner_platform_baseline_closed_postprocess_recovery',schema_version=4,
            old_runtime=old,new_runtime=new,source_manifest=source_manifest,source_model=self.q['model'],
            sdk_source=self.q['sdk_source'],model_revision=self.q['model_revision'],threshold=self.q['threshold'],
            completed_manifest=baseline_manifest,completed_baseline=str(current))
        rows=[]
        for i in range(8):
            name='trial-'+str(i)+'.json';a=write(source/'native'/name,dict(binding_fixture=i))
            b=write(current/'native'/name,dict(binding_fixture=i))
            rows.append(dict(name=name,original=a,current=b,equal_bytes=True))
        self.comparison=dict(all8_equal=True,new_Native_calls=0,model_revision='same-model',threshold=.018,
            baseline_manifest=baseline_manifest,files=rows)
        self.tests=dict(testsRun=30,expected_tests=30,errors=0,failures=0,skipped=0)
        self.terminal=dict(execution='completed',validity='valid',all_native_groups_closed=True,
            all8_baseline_observations_identical=True,new_Native_calls=0,original_failed_controller_not_relabelled=True,
            runtime=new,tests=write(self.gate/'tests.json',self.tests),
            exact_eight_pattern_comparison=write(self.gate/'comparison.json',self.comparison))
        self.q['runtime_transition']=dict(kind='verified_platform_baseline8',schema_version=1,old_runtime=old)
        self.refresh()

    def refresh(self):
        self.terminal['exact_eight_pattern_comparison']=self.write(self.gate/'comparison.json',self.comparison)
        self.q['runtime_transition']['acceptance_terminal']=self.write(self.gate/'terminal.json',self.terminal)

    def verify(self):
        return verify_source_design_gate(self.q,self.old,self.request,self.terminal,self.tests,self.gate)

    def test_completed_eight_trial_binding_keeps_old_runtime_and_limits_its_claim(self):
        proof=self.verify()
        self.assertEqual(proof['old_runtime'],self.old['runtime'])
        self.assertEqual(proof['runtime'],self.q['runtime'])
        self.assertFalse(proof['universal_platform_equivalence'])

    def test_legacy_request_cannot_silently_switch_runtime(self):
        self.q['schema_version']=4;del self.q['runtime_transition']
        with self.assertRaises(ValueError):self.verify()

    def test_changed_binary_is_not_a_system_dependency_transition(self):
        self.after['executable']=dict(sha256='changed-native')
        new=self.write(self.root/'runtime.json',self.after)
        self.q['runtime']=self.request['new_runtime']=self.terminal['runtime']=new;self.refresh()
        with self.assertRaisesRegex(ValueError,'unchanged_project_runtime'):self.verify()

    def test_missing_trial_and_changed_observation_bytes_are_refused(self):
        row=self.comparison['files'][-1];p=Path(row['current']['path']);p.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'observation_changed'):self.verify()
        p.unlink()
        with self.assertRaises((ValueError,FileNotFoundError)):self.verify()

    def test_partial_control_and_failed_assertion_cannot_authorize_new_cases(self):
        self.comparison['files'].pop();self.refresh()
        with self.assertRaisesRegex(ValueError,'eight_observations'):self.verify()
        self.tests['failures']=1;self.terminal['tests']=self.write(self.gate/'tests.json',self.tests);self.refresh()
        with self.assertRaisesRegex(ValueError,'complete_source_design_gate'):self.verify()

    def test_wrong_model_or_relabelled_failure_is_refused(self):
        self.request['model_revision']='another-model'
        with self.assertRaisesRegex(ValueError,'transition_control'):self.verify()
        self.request['model_revision']=self.q['model_revision']
        self.terminal['original_failed_controller_not_relabelled']=False;self.refresh()
        with self.assertRaisesRegex(ValueError,'transition_control'):self.verify()
