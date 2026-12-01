"""Live outer jobs with explicitly fake PE/runtime/SDK metadata; no native run."""
from copy import deepcopy
import hashlib
import os
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_group_reservation import GroupReservation,load,write
from windows_group_coordinator import GroupRun
from Scripts.StructTrain.AxoneTimeLearner.native_group_admission import prepare_tickets,admit

MIB=1024**2
GIB=1024**3


class NativeGroupAdmission(unittest.TestCase):
    def setUp(self):
        name='case-'+hashlib.sha256(self._testMethodName.encode()).hexdigest()[:12]
        self.root=Path(os.environ['AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT']).resolve(strict=True)/name
        self.root.mkdir(); write(self.root/'case-name.json',{'test_method':self._testMethodName})
        self.data=self.root/'data'; self.data.mkdir(); (self.data/'Runtime').mkdir()
        self.source=self.root/'sdk-fixture'; self.source.mkdir(); self.protocol=self.source/'protocol.json'
        write(self.protocol,{'kind':'axone_local_m4_observer_control_contract','schema_version':1,
            'protocol_id':'P5-local-m4-observer-control-v3','expected_test_ids':['FixtureM4.ObserverControl']})
        self.registry=GroupReservation.create(self.root/'registry',self.root/'host.lock',disk_capacity_bytes=16*MIB,
            memory_capacity_bytes=2*GIB,coordinator_memory_bytes=512*MIB,
            minimum_free_memory_bytes=GIB,minimum_free_disk_bytes=GIB)
        self.entry=Path(__file__).with_name('native_group_probe.py'); self.specs={}; self.tickets={}

    def inputs(self,count=1,release=None):
        workers=[]
        for i in range(count):
            case='case_'+str(i); runtime=self.data/'Runtime'/('r'+str(i)); runtime.mkdir()
            (runtime/'Test_PulseLib_StorageComponents.exe').write_bytes(b'explicitly fake PE metadata fixture')
            (runtime/'NeuroModelerConsole.ini').write_bytes(b'[General]\nfixture_only=1\n')
            self.specs[case]=dict(source_root=str(self.source),source_root_commit='0'*40,data_root=str(self.data),
                archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',runtime=str(runtime),protocol=str(self.protocol),
                test_id='FixtureM4.ObserverControl',output=str(self.data/'NativeChecks'/('case'+str(i))),
                memory_bytes=64*MIB,wall_seconds=1)
            workers.append(dict(case_id=case,python=str(Path(sys.executable).resolve()),entry=str(self.entry),
                arguments=['--ticket','../native-'+str(i)+'.json',*(['--release',str(release)] if release else [])],
                memory_bytes=256*MIB,maximum_processes=8,maximum_wall_seconds=45))
        return workers

    def prepare(self,reservation,manifest):
        self.tickets=prepare_tickets(reservation,manifest,self.specs)

    def ready(self,run):
        deadline=time.monotonic()+5
        while not all((w.output/'ready.json').exists() for w in run.workers.values()):
            if any(w.poll() is not None for w in run.workers.values()) or time.monotonic()>deadline:
                self.fail('admission probes did not become ready')
            time.sleep(.025)

    def probe(self,run,case='case_0'):
        return load(run.workers[case].output/'admission.json')

    def test_three_distinct_live_slots_admit_metadata_and_capture_real_membership(self):
        with self.registry:
            with GroupRun(self.registry,self.inputs(3),2*MIB,before_workers=self.prepare) as run:
                result=run.wait()
            self.assertTrue(result['all_workers_completed'])
            for case in run.workers:
                value=self.probe(run,case); self.assertTrue(value['admitted'])
                self.assertTrue(value['admission']['caller_kernel_job_membership_verified'])
                self.assertFalse(value['native_model_executed'])
            self.assertEqual(len({self.probe(run,c)['admission']['slot_lock'] for c in run.workers}),3)

    def test_caller_outside_declared_job_is_refused(self):
        release=self.root/'release.json'
        with self.registry:
            with GroupRun(self.registry,self.inputs(release=release),MIB,before_workers=self.prepare) as run:
                self.ready(run); spec=self.specs['case_0']
                with self.assertRaisesRegex(RuntimeError,'caller_not_in_declared_job'):
                    admit(self.tickets['case_0'],source_root=spec['source_root'],source_root_commit=spec['source_root_commit'],
                        data_root=spec['data_root'],archive_id=spec['archive_id'],runtime=spec['runtime'],protocol=spec['protocol'],
                        selected_test_id=spec['test_id'],output=spec['output'],memory_bytes=spec['memory_bytes'],wall_seconds=spec['wall_seconds'])
                release.write_text('{}'); self.assertTrue(run.wait()['all_workers_completed'])

    def test_changed_runtime_is_refused_before_any_native_launch(self):
        release=self.root/'release.json'
        with self.registry:
            with GroupRun(self.registry,self.inputs(release=release),MIB,before_workers=self.prepare) as run:
                self.ready(run)
                (Path(self.specs['case_0']['runtime'])/'Test_PulseLib_StorageComponents.exe').write_bytes(b'changed fake metadata')
                release.write_text('{}'); self.assertFalse(run.wait()['all_workers_completed'])
            self.assertEqual(self.probe(run)['error'],'native_group_runtime_changed')

    def test_semantically_equal_but_changed_ticket_bytes_are_refused(self):
        release=self.root/'release.json'
        with self.registry:
            with GroupRun(self.registry,self.inputs(release=release),MIB,before_workers=self.prepare) as run:
                self.ready(run); ticket=self.tickets['case_0']; ticket.write_bytes(ticket.read_bytes()+b' ')
                release.write_text('{}'); run.wait()
            self.assertEqual(self.probe(run)['error'],'native_group_ticket_registration_changed')

    def test_forged_creation_time_is_checked_against_actual_process(self):
        release=self.root/'release.json'
        with self.registry:
            with GroupRun(self.registry,self.inputs(release=release),MIB,before_workers=self.prepare) as run:
                self.ready(run); path=run.directory/'registration-0.json'; registration=load(path)
                registration['binding']['creation_filetime']='0'; write(path,registration,replace=True)
                release.write_text('{}'); run.wait()
            self.assertEqual(self.probe(run)['error'],'native_group_worker_identity_changed')

    def test_inner_memory_cannot_exceed_outer_worker_headroom(self):
        with self.registry:
            workers=self.inputs(); self.specs['case_0']['memory_bytes']=256*MIB
            with self.assertRaisesRegex(RuntimeError,'inner_limits'):
                GroupRun(self.registry,workers,MIB,before_workers=self.prepare)
            self.assertEqual(self.registry.quantities()['reserved_output_bytes'],0)

    def test_shared_runtime_directory_is_refused_before_workers_start(self):
        with self.registry:
            workers=self.inputs(2); self.specs['case_1']['runtime']=self.specs['case_0']['runtime']
            with self.assertRaisesRegex(RuntimeError,'overlapping_slots'):
                GroupRun(self.registry,workers,MIB,before_workers=self.prepare)
            self.assertEqual(self.registry.quantities()['reserved_output_bytes'],0)

    def test_requested_test_identity_cannot_be_substituted(self):
        with self.registry:
            workers=self.inputs(); workers[0]['arguments'].append('--wrong-test-id')
            with GroupRun(self.registry,workers,MIB,before_workers=self.prepare) as run: run.wait()
            self.assertEqual(self.probe(run)['error'],'native_group_requested_case_disagrees')

    def test_scientific_scope_is_refused(self):
        release=self.root/'release.json'
        with self.registry:
            with GroupRun(self.registry,self.inputs(release=release),MIB,before_workers=self.prepare) as run:
                self.ready(run); path=self.tickets['case_0']; ticket=load(path)
                ticket['execution_scope']='scientific_condition'; write(path,ticket,replace=True)
                release.write_text('{}'); run.wait()
            self.assertEqual(self.probe(run)['error'],'native_group_ticket_schema_or_scope')

    def test_ticket_of_another_live_worker_does_not_transfer_job_membership(self):
        release=self.root/'release.json'; after=self.root/'after.json'
        with self.registry:
            workers=self.inputs(2,release)
            workers[0]['arguments']+=['--after-release',str(after)]
            workers[1]['arguments'][1]='../native-0.json'
            with GroupRun(self.registry,workers,MIB,before_workers=self.prepare) as run:
                self.ready(run); release.write_text('{}'); run.workers['case_1'].wait()
                self.assertEqual(self.probe(run,'case_1')['error'],'native_group_caller_not_in_declared_job')
                after.write_text('{}'); run.wait()


if __name__=='__main__':
    unittest.main()
