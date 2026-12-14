"""Twelve new binding faults and three real kernel fixtures; fake PE only."""
import copy
import hashlib
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch
import frozen_m4_control_group as g
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import GroupReservation,load,record,write
from Scripts.StructTrain.AxoneTimeLearner.windows_group_coordinator import GroupRun

GIB=1024**3
MIB=1024**2


class ExternalControlGroup(unittest.TestCase):
    def setUp(self):
        root=Path(os.environ['AXONE_EXTERNAL_CONTROL_FIXTURES'])
        self.root=root/hashlib.sha256(self._testMethodName.encode()).hexdigest()[:12];self.root.mkdir()
        self.source=self.root/'fake-sdk';self.source.mkdir()
        self.data=self.root/'data';self.data.mkdir()
        self.protocol=self.root/'external-recipe.json'
        write(self.protocol,dict(kind='axone_local_m4_observer_control_contract',
            protocol_id='P5-local-m4-observer-control-v3',expected_test_ids=[g.h.TEST],explicitly_fake_physical_binding=True))
        self.probe=Path(__file__).with_name('frozen_m4_control_group_probe.py').resolve(strict=True)
        self.actual_validator=g.external_protocol_valid
        for name,value in (('external_protocol_valid',lambda *args:dict(fixture_only=True)),('slot_entry',lambda:self.probe)):
            scoped=patch.object(g,name,value);scoped.start();self.addCleanup(scoped.stop)
        self.specs={};self.requests={};self.tickets={}

    def inputs(self,count=1):
        workers=[]
        for i in range(count):
            case='parallel_'+str(i);runtime=self.data/'Runtime'/('ngc-2d04abb4-p'+str(i));runtime.mkdir(parents=True)
            (runtime/'Test_PulseLib_StorageComponents.exe').write_bytes(b'explicitly fake PE metadata; never loaded')
            (runtime/'NeuroModelerConsole.ini').write_bytes(b'[General]\nfixture_only=1\n')
            request=self.root/('request-'+str(i)+'.json');write(request,dict(fixture_only=True))
            self.requests[case]=request
            self.specs[case]=dict(source_root=str(self.source),source_root_commit=g.h.ROOT,data_root=str(self.data),
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime=str(runtime),protocol=str(self.protocol),
                test_id=g.h.TEST,output=str(self.data/'NativeChecks'/('ngc-2d04abb4-p'+str(i)+'-01')),
                memory_bytes=GIB,wall_seconds=3600)
            workers.append(dict(case_id=case,python=str(Path(sys.executable).resolve()),entry=str(self.probe),
                arguments=g.worker_arguments(request,i),memory_bytes=5*GIB//4,maximum_processes=8,maximum_wall_seconds=4200))
        return workers

    def manifest(self,workers):return dict(workers=[dict(w,entry=record(w['entry'])) for w in workers])
    def validate(self,workers):g.specifications_valid(self.specs,self.manifest(workers),self.requests)
    def test_explicit_external_single_slot(self):self.validate(self.inputs())
    def test_ten_distinct_bound_slots(self):self.validate(self.inputs(10))
    def test_scientific_test_cannot_replace_the_control(self):
        workers=self.inputs();self.specs['parallel_0']['test_id']='P4Main/Train'
        with self.assertRaises(ValueError):self.validate(workers)
    def test_native_memory_cannot_be_silently_changed(self):
        workers=self.inputs();self.specs['parallel_0']['memory_bytes']=GIB//2
        with self.assertRaises(ValueError):self.validate(workers)
    def test_outer_process_limit_is_exact(self):
        workers=self.inputs();workers[0]['maximum_processes']=32
        with self.assertRaises(ValueError):self.validate(workers)
    def test_another_registered_entry_is_refused(self):
        workers=self.inputs();manifest=self.manifest(workers);manifest['workers'][0]['entry']['sha256']='0'*64
        with self.assertRaises(ValueError):g.specifications_valid(self.specs,manifest,self.requests)
    def test_changed_slot_arguments_are_refused(self):
        workers=self.inputs();workers[0]['arguments'][-1]='../native-1.json'
        with self.assertRaises(ValueError):self.validate(workers)
    def test_shared_runtime_is_refused(self):
        workers=self.inputs(2);self.specs['parallel_1']['runtime']=self.specs['parallel_0']['runtime']
        with self.assertRaises(ValueError):self.validate(workers)
    def test_other_source_root_is_refused(self):
        workers=self.inputs(2);other=self.root/'other-sdk';other.mkdir();self.specs['parallel_1']['source_root']=str(other)
        with self.assertRaises(ValueError):self.validate(workers)
    def test_other_external_protocol_is_refused(self):
        workers=self.inputs(2);other=self.root/'other.json';write(other,load(self.protocol));self.specs['parallel_1']['protocol']=str(other)
        with self.assertRaises(ValueError):self.validate(workers)
    def test_a_fixture_recipe_cannot_use_production_protocol_admission(self):
        with self.assertRaisesRegex(ValueError,'pinned_external_protocol'):self.actual_validator(self.protocol,g.h.TEST)
    def test_unknown_slot_and_unbound_requests_are_refused(self):
        workers=self.inputs();workers[0]['case_id']='parallel_9'
        with self.assertRaises(ValueError):self.validate(workers)
        workers[0]['case_id']='parallel_0';self.requests={}
        with self.assertRaises(ValueError):self.validate(workers)

    def registry(self):
        return GroupReservation.create(self.root/'registry',self.root/'fixture.lock',disk_capacity_bytes=16*MIB,
            memory_capacity_bytes=13*GIB,coordinator_memory_bytes=GIB//2,minimum_free_memory_bytes=4*GIB,
            minimum_free_disk_bytes=64*GIB,maximum_workers=10)
    def prepare(self,reservation,manifest):self.tickets=g.prepare_tickets(reservation,manifest,self.specs,self.requests)
    def ready(self,run):
        end=time.monotonic()+15
        while not all((w.output/'ready.json').exists() for w in run.workers.values()):
            if any(w.poll() is not None for w in run.workers.values()) or time.monotonic()>end:self.fail('fixture_not_ready')
            time.sleep(.02)
    def requested(self):
        spec=self.specs['parallel_0']
        return dict(source_root=spec['source_root'],source_root_commit=spec['source_root_commit'],data_root=spec['data_root'],
            archive_id=spec['archive_id'],runtime=spec['runtime'],protocol=spec['protocol'],selected_test_id=spec['test_id'],
            output=spec['output'],memory_bytes=spec['memory_bytes'],wall_seconds=spec['wall_seconds'])
    def test_ten_actual_jobs_use_unchanged_sdk_admission_and_overlap(self):
        registry=self.registry()
        with registry:
            with GroupRun(registry,self.inputs(10),8*MIB,before_workers=self.prepare) as run:
                self.ready(run);write(run.directory/'release.json',dict(fixture_only=True));result=run.wait()
            self.assertTrue(result['all_workers_completed']);self.assertTrue(result['all_owned_worker_jobs_closed'])
            intervals=[];locks=set()
            for case,worker in run.workers.items():
                value=load(worker.output/'admission.json');self.assertTrue(value['admitted']);self.assertFalse(value['native_model_executed'])
                self.assertEqual(value['admission']['execution_scope'],'native_qualification_only')
                self.assertTrue(value['admission']['caller_kernel_job_membership_verified']);locks.add(value['admission']['slot_lock'])
                times=result['workers'][case]['process_times'];intervals.append([int(times[k]) for k in ('creation_filetime','exit_filetime')])
            self.assertEqual(len(locks),10);self.assertLess(max(v[0] for v in intervals),min(v[1] for v in intervals))
    def test_parent_outside_the_actual_job_cannot_borrow_a_ticket(self):
        registry=self.registry()
        with registry:
            with GroupRun(registry,self.inputs(),8*MIB,before_workers=self.prepare) as run:
                self.ready(run)
                with self.assertRaisesRegex(RuntimeError,'caller_not_in_declared_job'):g.common.admit(self.tickets['parallel_0'],**self.requested())
                write(run.directory/'release.json',dict(fixture_only=True));self.assertTrue(run.wait()['all_workers_completed'])
    def test_runtime_mutation_is_rejected_by_the_frozen_backend(self):
        registry=self.registry()
        with registry:
            with GroupRun(registry,self.inputs(),8*MIB,before_workers=self.prepare) as run:
                self.ready(run);(Path(self.specs['parallel_0']['runtime'])/'Test_PulseLib_StorageComponents.exe').write_bytes(b'changed fake metadata')
                write(run.directory/'release.json',dict(fixture_only=True));result=run.wait()
            self.assertFalse(result['all_workers_completed']);self.assertTrue(result['all_owned_worker_jobs_closed'])
            self.assertEqual(load(next(iter(run.workers.values())).output/'admission.json')['error'],'native_group_runtime_changed')


if __name__=='__main__':unittest.main()
