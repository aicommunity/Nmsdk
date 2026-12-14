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
HERE=C/'p8-archive632-tests-01'
OUT=HERE/'run-01'
sys.path[:0]=[str(HERE),str(C),str(C/'p8-peer624-source-01'),str(SDK)]
def worker():
    for row in json.loads((HERE/'source-files.json').read_bytes())['files']:
        raw=(HERE/row['name']).read_bytes()
        if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('source_byte_mismatch')
        ast.parse(raw)
    import copy
    import p8_minipc_traincal480_archive as contract
    original=HERE/'original589-startup'
    read=lambda p:json.loads(p.read_bytes())
    first=read(original/'first-native-claim.json');identity=read(original/'owned-job/owned-process.json')
    central=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\PrimaryClaims\P8PrivateTrainCal')/contract.KEY/'first-native-claim.json'
    if first!=read(central):raise ValueError('original_permanent_claim_bytes_mismatch')
    contract.claim_identity(first,original,identity)
    faults=[]
    for label in ('source','node','physical_key','creation','membership','memory','gate_bytes','configuration','placement','retry'):
        changed=copy.deepcopy(first)
        if label=='source':changed['producer_root']='0'*40
        elif label=='node':changed['execution_node']='RYZEN7-5825U'
        elif label=='physical_key':changed['physical_execution_sha256']='0'*64
        elif label=='creation':changed['original_coordinator']['current_kernel_identity']['creation_filetime']='1'
        elif label=='membership':changed['original_coordinator']['actual_named_Job_membership']=False
        elif label=='memory':changed['original_coordinator']['kernel_limits']['memory_bytes']-=1
        elif label=='gate_bytes':changed['original_gate_specification']['sha256']='0'*64
        elif label=='configuration':changed['exact_Git_configuration']['sha256']='0'*64
        elif label=='placement':changed['exact_Git_placement']['sha256']='0'*64
        else:changed['automatic_native_retry_allowed']=True
        try:contract.claim_identity(changed,original,identity)
        except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
        else:raise ValueError('modified_original_claim_accepted_'+label)
    (OUT/'actual-claim-controls.json').write_text(json.dumps(dict(complete=True,positive_original589_claim=True,
        negative_controls=faults,actual_checks=11,metadata_only=True,whole480_archive_attested=False),indent=2),encoding='utf-8')
    suite=unittest.defaultTestLoader.loadTestsFromNames(['test_archive_sealer_dispatch'])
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