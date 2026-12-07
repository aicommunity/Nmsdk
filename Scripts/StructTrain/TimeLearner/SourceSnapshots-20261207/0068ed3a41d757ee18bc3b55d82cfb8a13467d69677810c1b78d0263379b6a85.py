from pathlib import Path
import datetime,hashlib,json,os
T=Path(os.environ['TEMP']).resolve();D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
def load(p):return json.loads(Path(p).read_bytes())
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
fleet=load(T/'tl-fleet-further-parallel-20261201-a1.json');actual=load(T/'tl-plan-status-20261202-1653.json')
assert len(fleet['workers'])==6 and all(r['access']=='ok'for r in fleet['workers'])
win=next(r['result']for r in actual if r['name']=='Win14');assert win['jobs'][1]['terminal.json']['build_accepted']is False
build=win['jobs'][1]['build-result.json'];assert build['returncode']==0 and build['execution']=='descendants_remaining'and build['all_processes_closed']is True
cold=load(T/'tl-Jump12-cold-Rs32-snapshot-R6-dispatch-20261202.json')
evidence=dict(kind='timelearner_whole_plan_evening_status',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),complete_original_stages=[0],partial_original_stages=list(range(1,13)),
 all_original_requirements_retained=True,whole_plan_complete=False,completion_percentage=None,
 fleet=fleet,owned_jobs=actual,active_new_cold_Train=cold,
 scope='Current evidence and requirement review; no claim that all historical tests were rerun.',
 source_reports=['PlanRemainingWork-20261123.ru.md','PhysicalSnapshotNativeGate-20261202.json',
 'ClassicNs32IndependentReader-20261202.json','ClassicRsLong16IndependentReader-20261202.json',
 'BranchRsBalancedCadenceComparison-20261202.json','ScriptMigration362ServerAcceptance-20261202.json',
 'AlgorithmDescriptions/revision7/authoring-status-20261202.json'],scientific_verdict=None)
save(D/'PlanStatus-20261202-evening.json',evidence)
gate=load(D/'PhysicalSnapshotNativeGate-20261202.json')
gate['Windows14_build_followup'].update(build_accepted=False,scientific_experiment=False,
 closed_failure_20261202=win,returncode_zero_does_not_override_descendant_failure=True)
gate['current_scientific_Train_20261202']=dict(declaration=cold,
 latest_owned_readback=next(r['result']for r in actual if r['name']=='Jump12'),
 result_pending=True,old_failed_attempt_not_relabelled=True)
gate['historical_top_level_flags_scope']='Original declaration only; accepted_r6 and current_scientific_Train_20261202 describe later attempts.'
save(D/'PhysicalSnapshotNativeGate-20261202.json',gate)
ns=load(D/'ClassicNs32IndependentReader-20261202.json');assert ns['gallery_completion_20261202_1640UTC']['render']['value']['soma_figures']==256
ns['figures_rendered']=True;ns['visual_review_complete']=False;save(D/'ClassicNs32IndependentReader-20261202.json',ns)
author=load(D/'AlgorithmDescriptions/revision7/authoring-status-20261202.json')
author['additional_accepted_evidence_pending_DOCX_update']=dict(
 Classic_Rs_long16_reader='../../ClassicRsLong16IndependentReader-20261202.json',
 Classic_Ns32_reader_and_512_figures='../../ClassicNs32IndependentReader-20261202.json',
 Elder_geometry8_frozen_Test='../../ElderGeometry8NativeEvaluation-20261202.json',
 existing_rendered_DOCX_not_automatically_updated=True,all_pages_QA_still_required=True)
author['new_scientific_evidence_pending_integration']['status']='short16_completed_long16_primary_independently_verified_DOCX_integration_pending'
author['latest_drafts_still_require_regeneration_and_all_page_QA']=True
save(D/'AlgorithmDescriptions/revision7/authoring-status-20261202.json',author)
for p in [D/'PlanStatus-20261202-evening.json',D/'PhysicalSnapshotNativeGate-20261202.json',D/'ClassicNs32IndependentReader-20261202.json',D/'AlgorithmDescriptions/revision7/authoring-status-20261202.json']:load(p)
print(json.dumps(dict(metadata_validated=4,workers=6,current_Native=sum(r['native_processes']for r in fleet['workers']),Win14_SDK_accepted=False,whole_plan_complete=False)))
