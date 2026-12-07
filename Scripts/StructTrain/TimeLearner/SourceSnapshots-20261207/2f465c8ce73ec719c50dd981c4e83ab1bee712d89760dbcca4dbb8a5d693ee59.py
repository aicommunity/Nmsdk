from pathlib import Path
import json,os,datetime
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
def load(name):return json.loads((T/name).read_bytes())
source=load('tl-archive-source-and-Win14-failure-20261202.json')
win=next(r['observation']for r in source if r['name']=='Win14-train-failure')
stderr=next(v['stderr.log']for k,v in win.items()if k.endswith('train\\process'))
proof=next(r['observation']for r in source if r['name']=='split-archive26-proof')
assert proof['tests_value']['testsRun']==26 and proof['tests_value']['failures']==proof['tests_value']['errors']==proof['tests_value']['skipped']==0
assert proof['contained']['all_processes_closed']and proof['limits']['invocation_id']==proof['contained']['binding']['invocation_id']
closed=load('tl-closed-science-current-20261202.json');ns=next(r['observation']for r in closed if r['name']=='Worker4-cadence32')
assert len(ns['case_counts'])==32 and all(r['execution']=='completed'and r['validity']=='valid'for r in ns['case_counts'])
assert {r['phase']for r in ns['case_counts']}=={f'{c}-r{i}-{p}'for c in ['short','long']for i in range(8)for p in ['reset','preserve']}
doc=dict(kind='timelearner_scientific_and_export_progress',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 archive_contract=dict(declaration=load('tl-split-archive-contract26-dispatch-20261202.json'),acceptance=proof,real_split_primary_roundtrip_pending=True),
 queued_M40_primary=load('tl-M40-split-short16-archive-queued-20261202.json'),
 Win14_cold_Rs_failure=dict(evidence=load('tl-Win14-export-failure-bounded-20261202.json'),stderr=stderr,training_outcome='unknown_after_process_error',no_final_model=True,no_new_recognition_result=True,automatic_Train_retry=False,exact_failing_allocation_unknown=True),
 ClassicNs_cyclic32=dict(metadata_readback=ns,all_32_metadata_results_observed=True,full_primary_archive_and_independent_reader_and_visual_QA_pending=True,target_early_timing_not_yet_independently_reviewed=True),
 Elder_geometry8=dict(exact_native_boundary=load('tl-geometry8-exact-source-20261202.json'),full_audit_first_preparation=load('tl-Elder-geometry8-full-audit-dispatch-20261202.json'),first_preparation_failure='ImportError: retained Python actor does not export external_archive._data_root; failed before primary audit and before any new Train',full_audit_recovery=load('tl-Elder-geometry8-full-audit-r2-dispatch-20261202.json'),new_Train_repeated=False,full_audit_and_native_DATA_import_and_recognition_pending=True),
 export_cost_profile=load('tl-recorded-export-cost5-dispatch-20261202.json'),
 whole_plan_complete=False,whole_mode_matrix_complete=False,scientific_verdict=None)
path=R/'Docs/StructTrain/TimeLearner/ScientificProgress-20261202-afternoon.json'
path.write_text(json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7/authoring-status-20261202.json';a=json.loads(p.read_bytes())
a['new_completed_runs_pending_primary_review']=[dict(run='ClassicNs quarter-capacitance cyclic32',conditions=32,observations=256,source='Docs/StructTrain/TimeLearner/ScientificProgress-20261202-afternoon.json',status='metadata complete; full primary reader and figures pending'),dict(run='Elder ClassicNs geometry8',observations=403,training_outcome='budget_exhausted',status='complete native stopped state; full audit and recognition pending')]
p.write_text(json.dumps(a,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
print(json.dumps(dict(output=str(path),bytes=path.stat().st_size,metadata_conditions=32,contracts=26,full_plan_complete=False)))
