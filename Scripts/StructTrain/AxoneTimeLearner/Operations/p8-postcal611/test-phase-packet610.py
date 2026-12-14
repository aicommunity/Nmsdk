"""Bounded metadata-only phase suite test; no scientific runtime admission."""
import json
import os
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
HERE=C/'p8-phase-packet610-tests-01'
OUT=HERE/'run-01'
sys.path[:0]=[str(HERE),str(C),str(C/'p8-peer604-source-01'),str(SDK)]
def worker():
    os.environ['AXONE_READER_SOURCE_ROOT']=str(C/'p8-phase-suite609-tests-01/fixture')
    suite=unittest.defaultTestLoader.loadTestsFromName('test_p8_native_evaluation_request.NativeEvaluationRequestTests.test_native_packet_all_durations_and_cold_import_counts')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    record=dict(complete=result.wasSuccessful(),tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),durations_ms=[25,50,100,200,480],receiver_counts=[1,16],metadata_only=True,models_executed=False,scientific_evaluation_attested=False)
    (OUT/'verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    return 0 if result.wasSuccessful() else 1
if __name__=='__main__':
    if sys.argv[1:]==['--worker']:raise SystemExit(worker())
    OUT.mkdir(exist_ok=False)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    import bounded_windows_job_membership as bounded
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=OUT/'owned-job',memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600) as job:
        bounded.install(job);closed=job.wait()
    (OUT/'owner.json').write_text(json.dumps(closed,indent=2),encoding='utf-8')
    raise SystemExit(0 if closed['returncode']==0 and closed['all_processes_closed'] else 1)