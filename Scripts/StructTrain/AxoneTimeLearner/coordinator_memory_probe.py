"""Bounded real Windows polling regression; no neuron runtime is executed."""
import argparse
import ctypes as C
import gc
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]));sys.path.insert(0,str(HERE))
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from windows_group_coordinator import GroupRun,private_commit_bytes
from windows_group_reservation import GroupReservation,load,write,need


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('legacy','fixed','group','tests','wait'),required=True)
    p.add_argument('--protocol',type=Path);p.add_argument('--legacy',type=Path);p.add_argument('--release',type=Path)
    a=p.parse_args();need(os.name=='nt','memory_probe_windows_required')
    if a.mode=='wait':
        write('ready.json',{'pid':os.getpid()});deadline=time.monotonic()+120
        while not a.release.exists():
            need(time.monotonic()<deadline,'memory_probe_release_timeout');time.sleep(.01)
        return 0
    cfg=load(a.protocol)
    if a.mode=='tests':
        import unittest
        suite=unittest.TestSuite()
        for module,count in cfg['expected_regression_tests'].items():
            selected=unittest.defaultTestLoader.loadTestsFromName(module)
            need(selected.countTestCases()==count,'memory_probe_test_inventory:'+module);suite.addTests(selected)
        for key in ['AXONE_GROUP_COORDINATOR_TEST_ROOT','AXONE_TEN_WORKER_TEST_ROOT']:
            path=Path(key).resolve();path.mkdir();os.environ[key]=str(path)
        result=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
        accepted=result.wasSuccessful() and not result.skipped
        write('probe-result.json',dict(mode=a.mode,accepted=accepted,tests_run=result.testsRun,
            failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),models_executed=False))
        return 0 if accepted else 1
    api=_Windows();reader=private_commit_bytes
    if a.mode=='legacy':
        spec=importlib.util.spec_from_file_location('legacy_coordinator',a.legacy)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);reader=module.private_commit_bytes
    for _ in range(32):reader(api)
    gc.collect();before=private_commit_bytes(api);cache_before=len(C._pointer_type_cache);peak=before
    count=cfg[a.mode+'_iterations'];started=time.monotonic()
    if a.mode=='group':
        registry=GroupReservation.create(Path('registry').resolve(),Path('host.lock').resolve(),
            disk_capacity_bytes=16*1024**2,memory_capacity_bytes=3*1024**3,coordinator_memory_bytes=512*1024**2,
            minimum_free_memory_bytes=1024**3,minimum_free_disk_bytes=1024**3,maximum_workers=10)
        release=Path('release.json').resolve()
        workers=[dict(case_id='poll_'+str(i),python=sys.executable,entry=str(Path(__file__).resolve()),
            arguments=['--mode','wait','--release',str(release)],memory_bytes=128*1024**2,
            maximum_processes=2,maximum_wall_seconds=150) for i in range(10)]
        with registry:
            with GroupRun(registry,workers,8*1024**2) as group:
                deadline=time.monotonic()+15
                while not all((w.output/'ready.json').exists() for w in group.workers.values()):
                    need(group.poll() is None and time.monotonic()<deadline,'memory_probe_workers_not_ready');time.sleep(.01)
                for _ in range(100):need(group.poll() is None,'memory_probe_worker_ended')
                gc.collect();before=private_commit_bytes(api);cache_before=len(C._pointer_type_cache);peak=before
                for i in range(count):
                    need(group.poll() is None,'memory_probe_worker_ended')
                    if i%100==0:peak=max(peak,private_commit_bytes(api))
                gc.collect();after=private_commit_bytes(api);cache_after=len(C._pointer_type_cache)
                release.write_text('{}',encoding='utf-8');closure=group.wait()
            need(closure['all_workers_completed'] and closure['all_owned_worker_jobs_closed'],'memory_probe_group_not_closed')
            intervals=[w.result['process_times'] for w in group.workers.values()]
            overlap=max(int(v['creation_filetime']) for v in intervals)<min(int(v['exit_filetime']) for v in intervals)
            need(overlap and not registry.guard.exists() and registry.quantities()['reserved_output_bytes']==0,'memory_probe_group_released')
        write('group-closure.json',closure)
    else:
        for i in range(count):
            value=reader(api);need(type(value)is int and value>0,'memory_probe_invalid_measurement')
            if i%100==0:peak=max(peak,private_commit_bytes(api))
        gc.collect();after=private_commit_bytes(api);cache_after=len(C._pointer_type_cache)
    result=dict(kind='axone_coordinator_memory_probe',mode=a.mode,iterations=count,
        private_before=before,private_after=after,peak_sampled_private=peak,
        private_growth=after-before,pointer_cache_before=cache_before,pointer_cache_after=cache_after,
        pointer_cache_growth=cache_after-cache_before,elapsed_seconds=time.monotonic()-started,
        models_executed=False)
    if a.mode=='legacy':
        result['accepted']=result['pointer_cache_growth']==count and result['private_growth']>=cfg['legacy_minimum_growth_bytes']
    else:
        result['accepted']=result['pointer_cache_growth']==0 and max(after,peak)-before<=cfg['maximum_fixed_growth_bytes']
    if a.mode=='group':result.update(ten_workers_overlapped=overlap,all_owned_worker_jobs_closed=True)
    write('probe-result.json',result);print(json.dumps(result));need(result['accepted'],'memory_probe_regression_failed')
    return 0


if __name__=='__main__':raise SystemExit(main())
