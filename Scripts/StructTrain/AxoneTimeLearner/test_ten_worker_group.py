"""Ten real auxiliary Python workers, resource arithmetic and exact closure."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import time
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_group_reservation import GroupReservation,load,write
from windows_group_coordinator import GroupRun
from group_resource_plan import plan_group,GIB
from test_group_resource_plan import PROFILE,observation,requests


class TenWorkerGroup(unittest.TestCase):
    def values(self):
        profile=deepcopy(PROFILE);profile.update(schema_version=2,maximum_workers=10,native_memory_bytes=GIB,
            worker_tree_memory_bytes=5*GIB//4,coordinator_memory_bytes=GIB//2)
        observed=observation();observed.update(schema_version=2,logical_processors=12,free_disk_bytes=200*GIB,
            registry_available_disk_bytes=200*GIB)
        template=requests()[0];cases=[]
        for i in range(11):
            value=deepcopy(template);value.update(case_id='case_'+str(i),runtime_directory=profile['data_root']+'\\Runtime\\ten-'+str(i),
                output_directory=profile['data_root']+'\\NativeChecks\\ten-'+str(i));cases.append(value)
        return profile,observed,cases
    def test_six_physical_and_twelve_logical_admit_ten(self):
        result=plan_group(*self.values());self.assertEqual(result['worker_count'],10)
        self.assertEqual(result['required_available_memory_bytes'],17*GIB)
    def test_legacy_profile_keeps_old_three_limit(self):
        profile,observed,cases=self.values();profile.update(schema_version=1,maximum_workers=3)
        observed['schema_version']=1;observed.pop('logical_processors')
        self.assertEqual(plan_group(profile,observed,cases)['worker_count'],3)
    def test_missing_logical_count_cannot_assume_twelve(self):
        profile,observed,cases=self.values();observed.pop('logical_processors')
        with self.assertRaises(ValueError):plan_group(profile,observed,cases)
    def test_logical_count_limits_worker_count(self):
        profile,observed,cases=self.values();observed['logical_processors']=8
        self.assertEqual(plan_group(profile,observed,cases)['worker_count'],8)
    def test_memory_is_not_overcommitted_for_ten(self):
        profile,observed,cases=self.values();observed['available_memory_bytes']=17*GIB-1
        self.assertEqual(plan_group(profile,observed,cases)['worker_count'],9)
    def test_eleven_is_not_silently_admitted(self):
        result=plan_group(*self.values());self.assertEqual(result['deferred_case_ids'],['case_10'])
    def test_lost_owner_never_releases_ten_worker_resources(self):
        profile,observed,cases=self.values();observed['unfinished_owned_groups']=1
        with self.assertRaises(ValueError):plan_group(profile,observed,cases)
    def test_more_than_ten_requires_a_new_profile(self):
        profile,observed,cases=self.values();profile['maximum_workers']=11
        with self.assertRaises(ValueError):plan_group(profile,observed,cases)
    def test_ten_actual_service_jobs_overlap_and_close(self):
        root=Path(os.environ['AXONE_TEN_WORKER_TEST_ROOT']).resolve(strict=True);directory=root/'ten-overlap';directory.mkdir()
        release=directory/'release.json'
        registry=GroupReservation.create(directory/'registry',directory/'unit-host.lock',disk_capacity_bytes=32*1024**2,
            memory_capacity_bytes=4*GIB,coordinator_memory_bytes=512*1024**2,minimum_free_memory_bytes=GIB,
            minimum_free_disk_bytes=GIB,maximum_workers=10)
        entry=Path(__file__).with_name('windows_worker_probe.py')
        workers=[dict(case_id='worker_'+str(i),python=str(Path(sys.executable).resolve()),entry=str(entry),
            arguments=['wait-file','--release',str(release)],memory_bytes=256*1024**2,maximum_processes=8,maximum_wall_seconds=30) for i in range(10)]
        with registry:
            with GroupRun(registry,workers,16*1024**2) as run:
                deadline=time.monotonic()+15
                while not all((w.output/'ready.json').is_file() for w in run.workers.values()):
                    self.assertLess(time.monotonic(),deadline)
                    self.assertTrue(all(w.poll() is None for w in run.workers.values()));time.sleep(.025)
                bindings=load(run.directory/'state.json')['bindings']
                self.assertEqual(len(bindings),10);self.assertEqual(len({b['job_name'] for b in bindings.values()}),10)
                release.write_text('{}');result=run.wait()
            self.assertIs(result['all_workers_completed'],True);self.assertIs(result['all_owned_worker_jobs_closed'],True)
            intervals=[w.result['process_times'] for w in run.workers.values()]
            self.assertLess(max(int(v['creation_filetime']) for v in intervals),min(int(v['exit_filetime']) for v in intervals))
            self.assertFalse(registry.guard.exists());self.assertEqual(registry.quantities()['reserved_output_bytes'],0)
        write(directory/'observed-ten-worker-closure.json',result)
    def test_default_registry_does_not_authorize_ten(self):
        root=Path(os.environ['AXONE_TEN_WORKER_TEST_ROOT']).resolve(strict=True);directory=root/'default-cap';directory.mkdir()
        registry=GroupReservation.create(directory/'registry',directory/'unit-host.lock',disk_capacity_bytes=1024**2,
            memory_capacity_bytes=4*GIB,coordinator_memory_bytes=512*1024**2,minimum_free_memory_bytes=GIB,minimum_free_disk_bytes=GIB)
        self.assertEqual(registry.maximum_workers,3)


if __name__=='__main__':unittest.main(verbosity=2)
