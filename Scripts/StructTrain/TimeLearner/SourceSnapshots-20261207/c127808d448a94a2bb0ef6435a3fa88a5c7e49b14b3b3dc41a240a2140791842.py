from pathlib import Path
import datetime,hashlib,json,os,re,sys
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';P=Path('E:/Science-Repo/pulselib-classic-stale-routing-20261204')
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.property_drift import _source,_methods,_masked
rev='025652b1fbe94094edd2a44328c46ed02aeac9b9';prior='e685563db13be0204510f3da99c666b323513a30'
catalog=json.loads((D/'PropertyCurrentSourceReview-20261204.json').read_bytes())['current_declared_catalog']['properties']
index=json.loads((D/'PropertyConsumersCurrent-20261205.json').read_bytes())
keys={(x['component'],x['name'])for x in json.loads((D/'PropertyReview.json').read_bytes())['records']if x['contract']=='LegacyControlPropertyContracts.ru.md'};assert len(keys)==16
contract={}
for line in (D/'LegacyControlPropertyContracts.ru.md').read_text('utf8').splitlines():
 if line.startswith('|'):
  cells=[s.strip()for s in line.strip('|').split('|')]
  if len(cells)==4 and cells[0]in {n for c,n in keys}:contract[cells[0]]=dict(meaning_units_owner=cells[1],lifecycle=cells[2],limits=cells[3])
assert len(contract)==8
sources=[];bodies=[];failures=[]
for c in ['NNeuronTimeLearner','NNeuronTimeLearnerBranch']:
 text,ref=_source(P,rev,'Core/'+c+'.cpp');sources.append(ref);methods=_methods(text,c)
 for name in ['SetStructureBuildMode','SetPulseGeneratorClassName','SetNeuronClassName','SetSynapseClassName','SetCalculateMode','SetIsNeedToTrain','SetSpikesFrequency','SetAdditionalInputPattern','ABuild','AReset','ACalculate']:
  for x in methods[name]:
   bodies.append(dict(component=c,method=name,line=x['body_line'],body_sha256=hashlib.sha256(x['body'].encode()).hexdigest()))
   if name in ['ABuild','AReset','ACalculate']:
    for match in re.finditer(r'\breturn\s+false\s*;',_masked(x['body'])):failures.append(dict(component=c,method=name,line=x['body_line']+x['body'].count('\n',0,match.start())))
for path in ['Core/TimeLearner/NativeLearnerLifecycle.h','Core/TimeLearner/NativeTrainingService.cpp','Core/TimeLearner/NativeModelOwner.h','Core/TimeLearner/ConfiguredNativeOwner.h']:
 _,ref=_source(P,rev,path);sources.append(ref)
service,_=_source(P,rev,'Core/TimeLearner/NativeTrainingService.cpp');old_service,_=_source(P,prior,'Core/TimeLearner/NativeTrainingService.cpp')
body=_methods(service,'NativeTrainingService')['ObserveTrainingRequestAtBoundary'][0]['body'];old_body=_methods(old_service,'NativeTrainingService')['ObserveTrainingRequestAtBoundary'][0]['body'];assert body==old_body
rows=[]
noops={'SynapseClassName','SpikesFrequency','AdditionalInputPattern'}
for c,n in sorted(keys):
 p=next(x for x in catalog if(x['component'],x['name'])==(c,n));u=next(x for x in index['properties']if(x['component'],x['name'])==(c,n))
 rows.append(dict(component=c,name=n,type=p['type'],registration_flags=p['flags'],setter=p['setter'],source_defaults=p['default_mentions'],effective_after_build_or_load_default_attested=False,current_contract=contract[n],current_direct_consumers=u['uses'],compatibility_noop=n in noops,effective_experiment_factor=False if n in noops else 'mode_and_ownership_dependent',current_source_semantics_reviewed=True,individual_runtime_sweep_performed=False))
out=dict(kind='timelearner_current_legacy_control_property_source_reconciliation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),pulse_commit=rev,properties=rows,sources=sources,reviewed_methods=bodies,source_semantics_reviewed_own_properties=16,source_semantics_reviewed_shared_names=8,observed_request_service_body_identical_to_tested_prior=dict(pulse_commit=prior,method='ObserveTrainingRequestAtBoundary',body_sha256=hashlib.sha256(body.encode()).hexdigest()),historical_runtime_evidence=dict(document='RestObserved18Preservation-20261110.ru.md',root='f22cc7115d7b00d7154f9b577415efe736d78c09',pulse=prior,NativeObservedRequest_executed=13,NativeObservedRequest_passed=13,cohort_executed=14,cohort_passed=13,cohort_failed=1,cohort_not_run=4,scope='V2/N2, Classic/Branch, connected/direct requests, CalculateMode0/1, complete and partial stop; rest-storage-image failure is separate',new_current_runtime_execution=False),observed_connected_direct_rising_gap_still_open=False,external_data_source_activation_proven=False,legacy_lifecycle_false_return_sites=failures,legacy_lifecycle_bool_contract_complete=False,reserved_factor_preflight_fully_accepted=False,whole_stage1_accepted=False,whole_plan_complete=False,new_Native_calls=0,new_scientific_Train=False)
(D/'LegacyControlPropertyCurrentReconciliation-20261205.json').write_bytes((json.dumps(out,ensure_ascii=False,indent=2)+'\n').encode())
assert len(failures)==8
spec=dict(kind='timelearner_bounded_legacy_lifecycle_bool_gap',schema_version=1,id='LEGACY-LIFECYCLE-BOOL-001',pulse_source=rev,source_sites=failures,requirement='Build/Calculate/Reset return true; semantic configuration and training failures remain explicit typed diagnostics, never Exact or a successful scientific result.',new_mathematical_goal=False,previous_finite_AL_acceptance_reopened=False,status='source_confirmed_not_runtime_fixed',scope=['Classic and Branch legacy BuildStructure failure','Classic and Branch legacy resistance-bounds failure','Classic and Branch legacy ResetToUntrained failure','Classic and Branch legacy DatasetMatrix synchronization failure'],declared_production_test_ids=[f'LegacyLifecycleReturn.{topology}{case}'for topology in ['Classic','Branch']for case in ['BuildStructureFailureIsTyped','BuildBoundsFailureIsTyped','ResetUntrainedFailureIsTyped','ResetDatasetFailureIsTyped','HealthyNsBuildResetKeepsResponse','HealthyRsBuildResetKeepsResponse']],required_checks=['Reproduce the reachable failure with actual storage/environment and component lifecycle, not an extracted function body.','Retain typed operation diagnostic, keep invalid training stopped, and preserve the original failure cause.','Use normal Build/Reset/Calculate entry points and verify effective graph and scheduler behavior.','Healthy Ns/Rs models retain physical parameters and impulse response; no change to mathematical targets/tolerances.','Do not change setter/helper boolean semantics or common Rdk return handling.','Record source/runtime/observations and merge only after scoped acceptance.'],whole_stage1_accepted=False,whole_plan_complete=False,new_scientific_Train_required=False)
(D/'LegacyLifecycleBoolRemainder-20261205.json').write_bytes((json.dumps(spec,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(dict(properties=len(rows),observed_request_prior_pass=13,legacy_false_return_sites=len(failures),declared_new_cases=len(spec['declared_production_test_ids']),whole_stage1_accepted=False)))
