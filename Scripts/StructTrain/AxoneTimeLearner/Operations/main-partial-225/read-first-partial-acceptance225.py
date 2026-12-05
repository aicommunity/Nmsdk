import hashlib,json
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
p=ctl/'main-partial-225-owner-01/result.json';o=json.loads(p.read_bytes());assert o['finished']and o['complete']and o['unit_tests_passed']==10
rpath=data/'Experiments/retained-main-p6-225-000-01/result.json';r=json.loads(rpath.read_bytes());assert r['analysis_complete']
def rec(p):
 raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
v=dict(kind='axone_first_retained_main_p6_numeric_audit_acceptance',complete=True,unit_tests_passed=10,
 case_id=r['case_id'],actual_windows=r['actual_windows'],actual_samples=r['actual_samples'],
 numeric_identity_audit_complete=r['numeric_identity_audit_complete'],calibration=r['calibration'],
 missing_window_count=len(r['missing_windows']),first_missing_window=r['missing_windows'][0],last_missing_window=r['missing_windows'][-1],
 models_executed=False,new_training=False,new_calibration=False,native_execution_verified=False,complete_test_attested=False,
 classification_attested=False,original_failure_preserved=True,original_runtime_provenance_status_unchanged=True,
 analysis_pointer=o['pointer'],capacity_commit=o['capacity_commit'],evidence=[rec(p),rec(rpath)],
 reader_job={k:o['reader_job'][k]for k in ('execution','validity','returncode','all_processes_closed','descendants_terminated','wall_seconds')})
p=ctl/'first-retained-main-p6-225-acceptance.json';assert not p.exists();p.write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({k:v[k]for k in ('complete','actual_windows','actual_samples','missing_window_count')}))
