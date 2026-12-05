"""Compact the ten real closed audits, without copying primary samples to Git."""
import hashlib,json,socket
from pathlib import Path
CTL=Path(r'C:\Projects\nmsdk-axone-control');DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
assert socket.gethostname().upper()=='AQUA3060'
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
owner_path=CTL/'remaining-main-partial-225-owner-01/result.json';owner=read(owner_path)
assert owner['finished'] and owner['complete'] and owner['conditions']==10
first=read(CTL/'main-partial-225-owner-01/result.json');assert first['complete'] and first['unit_tests_passed']==10
rows=[]
for i in range(10):
    name=f'retained-main-p6-225-{i:03d}-01';path=DATA/'Experiments'/name/'result.json';r=read(path)
    j=first['reader_job']if i==0 else next(v['reader_job']for v in owner['readers']if v['ordinal']==i)
    assert j['execution']=='completed' and j['validity']=='valid' and j['returncode']==0 and j['all_processes_closed'] and not j['descendants_terminated']
    assert r['analysis_complete'] and r['numeric_identity_audit_complete'] and not r['native_execution_verified'] and not r['complete_test_attested']
    pointer=DATA/'Seals'/name/'pointer.archive.json';p=read(pointer);assert p['status']['analysis_complete']
    rows.append(dict(case_id=r['case_id'],actual_windows=r['actual_windows'],actual_samples=r['actual_samples'],
        calibration_state=r['calibration']['state'],calibration_confirmed=r['calibration']['confirmed'],
        missing_windows=len(r['missing_windows']),first_missing=r['missing_windows'][0],last_missing=r['missing_windows'][-1],
        original_native_execution=r['original_process']['execution'],original_runtime_provenance=r['original_process']['runtime_provenance'],
        closed_reader_wall_seconds=j['wall_seconds'],analysis_pointer=record(pointer),full_analysis=record(path)))
value=dict(kind='axone_ten_retained_main_p6_numeric_audit_acceptance',complete=True,unit_tests_passed=10,
    conditions=10,actual_windows=sum(r['actual_windows']for r in rows),actual_samples=sum(r['actual_samples']for r in rows),
    missing_windows=sum(r['missing_windows']for r in rows),numeric_identity_audits_complete=True,
    models_executed=False,new_training=False,new_calibration=False,native_execution_verified=False,complete_test_attested=False,
    classification_attested=False,original_failure_preserved=True,original_runtime_provenance_status_unchanged=True,
    remaining_scientific_dispatch_authorized=False,cases=rows,owner=record(owner_path))
assert value['actual_windows']==owner['actual_windows']==2283 and value['missing_windows']==owner['missing_windows']==547
target=CTL/'ten-retained-main-p6-225-acceptance.json';assert not target.exists()
target.write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps({k:value[k]for k in ('complete','conditions','actual_windows','actual_samples','missing_windows')}))
