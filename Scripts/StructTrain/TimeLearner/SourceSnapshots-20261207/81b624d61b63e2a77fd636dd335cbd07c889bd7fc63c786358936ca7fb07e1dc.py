from pathlib import Path
import os,sys,json,subprocess,hashlib,datetime
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary').resolve();V=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.property_drift import catalog
from Scripts.StructTrain.TimeLearner.inherited_properties import catalog as inherited_catalog
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
SNAPSHOT='ec90f3bceeab6baef646b67207bfa9fbe95f0771'
sources={};text_representations=[]
def get(name):
    rel='Docs/StructTrain/TimeLearner/'+name
    raw=subprocess.check_output(['git','-C',str(R),'show',SNAPSHOT+':'+rel]);blob=subprocess.check_output(['git','-C',str(R),'rev-parse',SNAPSHOT+':'+rel],text=True).strip()
    sources[name]=dict(repository='root',commit=SNAPSHOT,path=rel,blob=blob,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    return json.loads(raw)if name.endswith('.json')else raw.decode('utf8')
def bound(ref):
    name=ref.get('file',ref.get('document'));assert name
    value=get(name);r=sources[name]
    if r['bytes']!=ref['bytes']or r['sha256']!=ref['sha256']:
        # Earlier report refs captured physical checkout CRLF. Preserve those
        # exact bytes and explicitly bind only this known text transformation;
        # never normalize runtime, model, observation or code evidence.
        assert name.endswith(('.md','.json'))and'/'not in name and'\\'not in name,name
        raw=(V/name).read_bytes();assert len(raw)==ref['bytes']and hashlib.sha256(raw).hexdigest()==ref['sha256'],name
        gitraw=subprocess.check_output(['git','-C',str(R),'show',SNAPSHOT+':'+r['path']])
        assert raw.replace(b'\r\n',b'\n')==gitraw,name
        item=dict(file=name,previous_workspace=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),Git_source=r,only_CRLF_to_LF_difference=True,scientific_text_changed=False)
        if item not in text_representations:text_representations.append(item)
    return value
l=get('CurrentPropertyLedger-20261205.json');P=Path('E:/Science-Repo/pulselib-capacitance-acceptance');D=Path('E:/Science-Repo/rdk-class-image-portability')
fresh=catalog(P,l['pulse_commit']);assert fresh==bound(l['current_catalog'])['catalog']
configured=bound(l['inherited_review']);inherit=inherited_catalog(P,l['pulse_commit'],D,l['rdk_commit']);assert inherit==configured['inherited_catalog']
current={(r['component'],r['name']):r for r in fresh['properties']};assert len(current)==217
coverage=get('ReviewedContractCoverage-20261202.json');contracts={c['ID']:c for c in coverage['contracts']};assert set(contracts)=={p+str(i)for p in('A','L')for i in range(1,9)}
assert all(c['status']=='proven_in_declared_mechanism_scope'for c in contracts.values())
assert get('FiniteAlgorithmLifecycleRemainder-20261203.json')['original_A1_A8_L1_L8_contracts_complete']
assert get('MixedInhibitionCrossPlatformChecks-20261203.json')['H1_accepted']
assert get('LegacyLifecycleBoolAccepted-20261205.json')['accepted']
bound(l['latest_lifecycle_overlay'])
families={};family_by_review={}
mapping={'LegacyControl':['L1','L2','L4','L5','L7','A8'],'Diagnostic':['A1','A5','A6','L2','L5'],'Normalization':['A2','A3','A4','A6','A8'],'Physics':['A7','L1','L3','L4','L5'],'TimingTarget':['A1','A2','A4','A5','A6','L3','L4','L7'],'Calibration':['L6','L7','A6'],'ResetLogging':['L2','L7','A8'],'Configured':['A7','A8','L1','L5','L7'],'Inherited':['L1','L2','L3','L5']}
for f in l['families']:
    text=bound(f['contract']);review=bound(f['source_review']);name=f['family'];assert len(review['properties'])==f['own_original_records']
    for rec in review.get('historical_and_current_runtime_evidence',[]):
        if isinstance(rec,dict)and('file'in rec or'document'in rec)and'bytes'in rec:bound(rec)
    families[name]=dict(declared_own_records=f['own_original_records'],contract=f['contract']['file'],source_review=f['source_review']['file'],mechanism_contracts=mapping[name],additional_current_evidence=['MixedInhibitionCrossPlatformChecks-20261203.json','LegacyGrowthFrozenInhibitionAcceptance-20261204.json']if name=='Physics'else['PostTuneNativeModeAcceptance-20261130.ru.md']if name=='Calibration'else['AuditFlagDefault.ru.md','HistoricalAugustColdStart.ru.md']if name=='ResetLogging'else[],all_own_properties_have_current_semantic_review=True,individual_runtime_sweep_claimed=False)
    for n in families[name]['additional_current_evidence']:get(n)
    family_by_review[f['source_review']['file']]=(name,review,text)
rows=[]
for r in l['original_records']:
    key=(r['component'],r['name']);assert current[key]==r['current_declaration']
    name,review,text=family_by_review[r['source_semantic_review']['file']];s=review['properties'][r['review_row_index']]
    assert(s['component'],s['name'])==key and s['current_source_semantics_reviewed']and r['name']in text
    noop=s.get('compatibility_noop',False);role=s.get('role','compatibility_noop'if noop else'legacy_control_or_model_selector')
    rows.append(dict(component=key[0],name=key[1],category='original_own',family=name,semantic_role=role,source_declaration_matches=True,source_review_file=r['source_semantic_review']['file'],source_review_row=r['review_row_index'],contract=r['contract'],mechanism_contracts=mapping[name],mode_and_owner_semantics_from_current_review=True,declared_Default_is_not_arbitrary_storage_effective_default=True,compatibility_noop=noop,individual_runtime_factor_sweep_attested=False,persistence_boundary=r['persistence_boundary'],latest_source_overlay=r['latest_source_overlay']))
for r in l['configured_records']:
    key=(r['component'],r['name']);assert current[key]==r['current_declaration']
    assert current[key]in configured['configured_own_properties']
    assert r['name']in get(r['contract'])
    rows.append(dict(component=key[0],name=key[1],category='configured_own',family='Configured',source_declaration_matches=True,source_review_file=r['review'],contract=r['contract'],mechanism_contracts=mapping['Configured'],mode_and_owner_semantics_from_current_review=True,individual_runtime_factor_sweep_attested=False))
assert len(rows)==217 and len({(r['component'],r['name'])for r in rows})==217
for r in inherit['shared_records']:
    assert len(r['applies_to'])==2
    for component in r['applies_to']:
        rows.append(dict(component=component,name=r['name'],category='inherited_application',family='Inherited',owner=r['owner'],type=r['type'],flags=r['flags'],setter=r['setter'],contract='InheritedPropertyContracts.ru.md',source_review_file=l['inherited_review']['file'],mechanism_contracts=mapping['Inherited'],source_declaration_matches=True,individual_runtime_factor_sweep_attested=False))
assert len(rows)==235 and len({(r['component'],r['name'])for r in rows})==235
for ref in configured['inherited_runtime_credit']:bound(ref)
for n in ['LegacyControlPropertyContracts.ru.md','InheritedPropertyContracts.ru.md','TimingFiniteValidation.ru.md','ControllerCapabilityReconciliation.json','NeuronBuildModeCoverageAccepted-20261205.json','FinalScientificMatrixCredit-20261205.json']:get(n)
anchors=[]
for ID,c in contracts.items():
    anchors.append(dict(ID=ID,scope=c.get('scope','L8 physical-data-first export and actual diagnostic transfer'),case_ids=[e['case_id']for e in c['reviewed_evidence']if'case_id'in e],evidence_documents=sorted({e['source']for e in c['reviewed_evidence']if'source'in e}),individual_public_property_isolation_proven=False))
noops=[r for r in rows if r.get('compatibility_noop')];assert len(noops)==6 and {r['name']for r in noops}=={'AdditionalInputPattern','SpikesFrequency','SynapseClassName'}
source_guards=[]
for path in ['Scripts/StructTrain/TimeLearner/native_pipeline_worker.py','Scripts/StructTrain/TimeLearner/composite_configuration.py','Scripts/StructTrain/TimeLearner/native_model_spec.py']:
    raw=subprocess.check_output(['git','-C',str(R),'show',SNAPSHOT+':'+path]);source_guards.append(dict(repository='root',commit=SNAPSHOT,path=path,blob=subprocess.check_output(['git','-C',str(R),'rev-parse',SNAPSHOT+':'+path],text=True).strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
result=dict(kind='timelearner_property_requirement_evidence_acceptance',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root=SNAPSHOT,pulse_commit=l['pulse_commit'],rdk_commit=l['rdk_commit'],fresh_own_catalog_equal_to_current_accepted_catalog=True,fresh_inherited_catalog_equal_to_current_accepted_catalog=True,own_declarations=217,original_own=211,configured_own=6,shared_inherited_names=9,inherited_applications=18,total_effective_rows=235,rows=rows,families=families,mechanism_contract_anchors=anchors,all16_declared_A_L_contracts_accepted_in_their_scopes=True,H1_and_latest_bool_scalar_followups_credited=True,sources=list(sources.values()),checkout_text_representations=text_representations,typed_factor_admission_source_guards=source_guards,compatibility_noop_rows=noops,required_parameter_registry_columns_and_evidence_links_complete=True,source_semantic_and_scoped_mechanism_binding_acceptance_complete=True,all217_arbitrary_property_assignments_runtime_tested=False,all_connected_XML_Copy_crossproducts_claimed=False,all_storage_profile_effective_defaults_attested=False,unknown_values_or_historical_failures_promoted=False,scope_basis='Accepted CompletionBoundaryProposal02Dec: reuse exact A/L/H1 proof and current consumer review; no Cartesian property assignment sweep. Per-row behavior anchors do not prove an individually isolated numeric factor.',remaining_original_stage1_work=['Final historical/provenance join acceptance; preserve unknown original runtime and criterion epochs.'],whole_stage1_accepted=False,whole_plan_complete=False,new_Native_calls=0,new_scientific_Train=0)
write_json_record(V/'PropertyRequirementEvidenceAccepted-20261205.json',result,output_root=V.resolve())
print(json.dumps(dict(total_effective_rows=235,current_own_catalog_recomputed=True,current_inherited_catalog_recomputed=True,source_documents=len(sources),noops=6,all_arbitrary_property_runtime_assignments_attested=False,whole_plan_complete=False)))
