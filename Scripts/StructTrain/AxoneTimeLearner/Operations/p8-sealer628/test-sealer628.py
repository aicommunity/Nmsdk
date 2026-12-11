"""Bounded metadata regressions for shared accounting; no scientific runtime."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
HERE=C/'p8-sealer628-tests-01'
OUT=HERE/'run-01'
sys.path[:0]=[str(HERE),str(C),str(C/'p8-peer624-source-01'),str(SDK)]
def worker():
    for row in json.loads((HERE/'source-files.json').read_bytes())['files']:
        raw=(HERE/row['name']).read_bytes()
        if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('source_byte_mismatch')
        ast.parse(raw)
    suite=unittest.defaultTestLoader.loadTestsFromNames(['test_cohort_reader_accounting','test_archive_sealer_dispatch'])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    record=dict(complete=result.wasSuccessful(),tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),metadata_only=True,models_executed=False,new_reservations_created=False,whole_archive_scientific_acceptance=False,sealer_source_AST_checked=True)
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