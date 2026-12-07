from pathlib import Path
import os,json,datetime
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner'
d=json.loads((T/'tl-win8-closed-Train-detail-20261202.json').read_bytes())
base='D:\\Projects\\TimeLearnerWorker\\jobs\\'+d['job']+'\\train'
result=d['files'][base+'\\process-result.json']
assert result['value']['execution']=='process_error' and result['value']['all_processes_closed']
assert result['value']['returncode']==2 and d['stderr.log']['tail'].strip()=='TimeLearner training job: bad allocation'
assert d['native_summary']['trial_jsons']==d['native_summary']['trial_csvs']==156
v=dict(kind='timelearner_closed_windows_20k_Train_allocation_failure',schema_version=1,UTC=d['UTC'],job=d['job'],
    control_commit='62c848544d6568bd3ad6847663932e2d572d5a01',
    request_sha256='9a208d1ca33300a701c25cd1aea7512590c71f0573c8a79fa8a3b04195828f47',
    worker='10.245.1.8',process_result=result,stderr=d['stderr.log'],native_summary=d['native_summary'],
    classification=dict(execution='process_error',reason='bad_allocation',training='unknown_no_final_export',calibration='not_run',evaluation='not_run'),
    no_automatic_Native_retry=True,live_runtime_not_modified=True,original_primary_retained=True,
    primary_directory=base,full_primary_archive_pending=True,allocation_site_not_proven=True,
    R6_physical_first_runtime=False,new_scientific_result=False,scientific_verdict=None,
    acceptance_contract='L8',new_requirement_added=False)
(D/'ClassicRs20kAllocationFailure-20261202.json').write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print('Saved compact closed-process evidence; no primary data copied into Git.')
