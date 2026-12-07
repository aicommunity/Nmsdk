import sys,os,json,hashlib,datetime,difflib
from pathlib import Path
R=Path.cwd();sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner import property_drift as pd,inherited_properties as ip
D=R/'Docs/StructTrain/TimeLearner';P=Path('E:/Science-Repo/pulselib-capacitance-acceptance');C='70198e9f477c8ca178d2d496da3ba71e240f6556';K=Path('E:/Science-Repo/rdk-class-image-portability');KC='33e9b664306b49ad93d2fd7886c249f1026407fa'
old=json.loads((D/'ConfiguredPropertyReview-20261203.json').read_bytes());cat=json.loads((D/'CurrentPropertyCatalog-20261205.json').read_bytes())['catalog'];methods={};same=[]
for comp in ['NNeuronTimeLearner','NNeuronTimeLearnerBranch']:
 src,_=pd._source(P,C,'Core/'+comp+'.cpp');methods[comp]=pd._methods(src,comp)
for r in old['selected_methods']:
 b=pd._single_method(methods[r['component']],r['method']);sha=hashlib.sha256(b['body'].encode()).hexdigest();row=dict(component=r['component'],method=r['method'],before=old['source_commit'],current=C,before_sha256=r['body_sha256'],current_sha256=sha,unchanged=sha==r['body_sha256'])
 if not row['unchanged']:
  assert r['method']=='ABuild'
  assert r['body'].split(' bool res(true);')[0]==b['body'].split(' const bool retry_legacy_lifecycle')[0]
  row.update(native_configured_prefix_unchanged=True,reviewed_delta=list(difflib.unified_diff(r['body'].splitlines(),b['body'].splitlines(),n=2)),delta_scope='Legacy-only typed failure latch/retry after native early branches. Accepted latest20 actual lifecycle cases; configured native construction prefix unchanged.')
 same.append(row)
assert len([r for r in same if r['unchanged']])==6 and len(same)==8
props=[r for r in cat['properties'] if r['name'] in ['ControllerVersion','ControllerConfiguration','ConfiguredModelInitialized']];assert len(props)==6
shared=ip.catalog(P,C,K,KC);assert shared['shared_count']==9
prior=json.loads((D/'InheritedPropertySource.json').read_bytes());changes=[]
for oldr in prior['shared_records']:
 newr=next(r for r in shared['shared_records'] if r['name']==oldr['name']);s={(r['method'],r['body_sha256']) for r in oldr['consumers']}
 changes.append(dict(name=oldr['name'],current_consumers=newr['consumers'],changed_bodies=[r for r in newr['consumers'] if (r['method'],r['body_sha256']) not in s]))
def ref(n):
 raw=(D/n).read_bytes();return dict(file=n,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
extra=[]
for n in ['Core/Engine/UProperty.h','Core/Engine/UContainer.cpp','Core/Engine/UModule.cpp']:
 _,r=pd._source(K,KC,n);extra.append(r)
x=dict(kind='timelearner_configured_and_inherited_current_source_reconciliation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),pulse_commit=C,rdk_commit=KC,configured_own_properties=props,configured_selected_method_continuity=same,configured_contract=ref('ConfiguredPropertyContracts.ru.md'),prior_configured_review=ref('ConfiguredPropertyReview-20261203.json'),configured_interpretation=old['interpretation'],inherited_catalog=shared,inherited_contract=ref('InheritedPropertyContracts.ru.md'),inherited_prior_body_delta=changes,extra_Rdk_sources=extra,reviewed_current_Rdk_delta='Against inherited source0a1c1d05: UProperty.h unchanged; UContainer.cpp adds exception operation-ledger propagation to Default/Reset/Calculate/Build and makes Build bool unconditionally true instead of build_success. Setters, Copy, Activity scheduling, TimeStep, timing limits and logging happy-path logic in this selected catalog are unchanged. Latest lifecycle tests separately exercise typed failure/recovery; source equivalence of failures is not claimed.',inherited_runtime_credit=[ref(n) for n in ['InheritedPropertyNormalGateValidation.json','InheritedPropertyNormalAsanComparison.json','InheritedPropertyCorrectedVisualQA.json','PooledPropertyBindings.ru.md','ReviewedContractCoverage-20261202.json','FiniteAlgorithmLifecycleRemainder-20261203.json','LegacyLifecycleBoolAccepted-20261205.json']],limitations=['Inherited runtime.progress.full_acceptance=false is an old broader campaign snapshot, not automatically changed by this source reconciliation. Its tests and unresolved historical visual/debug scope are credited separately.','No claim that every connected/external assignment, every XML/Copy/reuse combination or all2651 historical PNG were manually examined. Current finite L1-L7 scope remains explicit.','Default mentions are not evaluated effective storage defaults; Copy is not a recursive physical-dynamics checkpoint.','Current217 own members and9 shared names(18 effective inherited rows) are counted separately.'],new_Native_calls=0,source_only_reconciliation=True,runtime_property_matrix_complete=False,whole_stage1_accepted=False,whole_plan_complete=False)
(D/'ConfiguredInheritedPropertyCurrentReconciliation-20261205.json').write_bytes((json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode())
print('configured6:6 selected bodies unchanged,2 legacy ABuild deltas reviewed; inherited9 catalog refreshed')
