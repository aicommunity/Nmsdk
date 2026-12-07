from pathlib import Path
import os,json,datetime
T=Path(os.environ['TEMP']).resolve();D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
p=D/'FiniteRemainingNativeChecks-20261202.json';d=json.loads(p.read_bytes())
latest={n:json.loads((T/('tl-finite-native-acceptance-repaired-'+n+'-20261202-dispatch.json')).read_bytes())for n in ['14','8']}
d['actual_repaired_dispatches']=latest;d['original_failed_build_outcome_unchanged']=True
d['closed_build_audit_passed']=True;d['new_native_results_accepted']=False;d['no_new_algorithm_requirements']=True
p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'ReviewedContractCoverage-20261202.json';v=json.loads(p.read_bytes());by={r['ID']:r for r in v['contracts']};ids=latest['8']['request']['expected_test_ids']
selected={'L4':ids[:12],'L5':[ids[12]],'L6':[ids[13]],'L7':[ids[14]]}
for ID,tests in selected.items():
 row=by[ID];row['prior_status']=row['status'];row['status']='awaiting_declared_native_acceptance'
 row['declared_acceptance']=dict(document='FiniteRemainingNativeChecks-20261202.json',expected_test_ids=tests,
  job_id=latest['8']['request']['job_id'],control_commit=latest['8']['launch']['control_commit'],request_sha256=latest['8']['launch']['request_sha256'],
  mathematical_target_changed=False,new_requirement_added=False)
 row['remaining']=['Принять фактические JUnit/closure и прочитанные assertions перечисленных cases; при отказе исправить только конкретный затронутый контракт.']
v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();v['existing_evidence_reviews_remaining']=0
v['declared_native_acceptance_contracts']=4;v['finite_remaining_checks']='FiniteRemainingNativeChecks-20261202.json'
assert sum(r['status']=='proven_in_declared_mechanism_scope'for r in by.values())==11
assert sum(r['status']=='known_missing_acceptance'for r in by.values())==1
p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print('Finite remaining acceptance: 15 exact cases for L4-L7; independent Windows R6 18+5; L8 remains separate. No whole-stage completion.')
