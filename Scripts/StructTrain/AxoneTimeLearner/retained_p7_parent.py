"""Read a genuine retained P6 parent without inventing a completed old study.

Every model file comes from the captured continuation. Its bytes remain tied
to the failed original, the independently read prefix and the exact missing
windows. This layer does not close the global P6 matrix or launch P7.
"""
import json,re,subprocess
from pathlib import Path
import distributed_main_completion as c
import main_evaluation_lineage as h

EVIDENCE='retained_main_composite'
REFS=('original_native_pointer','partial_analysis_pointer','tail_native_pointer','tail_analysis_pointer')
ROLES=('original_failed_native','analysis','accepted_native','analysis')

def need(value,reason):
    if not value:raise ValueError('P7_retained_parent_'+reason)

def reference_contract(value):
    import accounted_parent_catalog as accounted
    if value.get('kind') == accounted.REFERENCE:return accounted.reference_contract(value)
    return c.reference_contract(value)

def catalog_handoff(data,reference,output_adapter,adapter):
    import accounted_parent_catalog as accounted
    if reference.get('kind') == accounted.REFERENCE:return accounted.handoff(data,reference,output_adapter,adapter)
    return c.handoff(data,reference,output_adapter,adapter)

def shape(binding):
    """Declaration only; every byte and actual pointer is checked by admission."""
    need(binding.get('kind')=='axone_robustness_frozen_parent_binding'and type(binding.get('schema_version'))is int and
        binding['schema_version']==2 and binding.get('evidence_kind')==EVIDENCE and binding.get('source_family')=='P4'and
        binding.get('model_id')in c.universe()[:10]and type(binding.get('span_ms'))is int and binding['span_ms']==100 and
        binding.get('classifier_accepted_before_test')is False,'finite_binding_scope')
    evidence=binding['retained_parent_evidence']
    need(evidence.get('kind')=='axone_retained_main_p6_parent_evidence'and type(evidence.get('schema_version'))is int and evidence['schema_version']==1 and
        evidence.get('original_root_commit')==c.ORIGINAL and evidence.get('continuation_root_commit')==c.TAIL and
        evidence.get('original_native_execution_verified')is False and evidence.get('composite_native_execution_verified')is False and
        evidence.get('new_tail_native_execution_verified')is True and evidence.get('original_runtime_uncertainty_preserved')is True,'unpromoted_evidence')
    need(set(evidence['pointers'])==set(REFS)and binding['evaluation_native_pointer']==evidence['pointers']['tail_native_pointer']and
        binding['evaluation_analysis_pointer']==evidence['pointers']['tail_analysis_pointer'],'tail_is_not_original')
    reference_contract(evidence['completed_main_catalog'])

def member_record(data,proof,path,artifact=None):
    """Bind compressed or identity metadata to its actual sealed inventory."""
    path=Path(path);folder=c.member(data,proof['attempt_relative']);need(path.is_relative_to(folder),'artifact_scope')
    stored=c.record(path)
    if artifact is None:artifact=dict(encoding='identity',stored_bytes=stored['bytes'],stored_sha256=stored['sha256'],raw_bytes=stored['bytes'],raw_sha256=stored['sha256'])
    ref=dict(data_relative_path=path.relative_to(data).as_posix(),**{k:artifact[k]for k in('encoding','stored_bytes','stored_sha256','raw_bytes','raw_sha256')})
    c.artifact_member(data,proof,ref);return ref

def document(data,proof,ref,codec):
    c.artifact_member(data,proof,ref);path=c.member(data,ref['data_relative_path'])
    return json.loads(codec.payload(path.parent,dict(ref,path=path.name)))

def semantic(condition,original,partial,tail,lock,archive,corpus,study):
    """Pure checks of actual decoded documents; no surrogate P6 analysis."""
    name=condition['id'];need(name in c.universe()[:10]and original['id']==name,'finite_original_case')
    need(study.get('kind')=='axone_retained_main_p6_continuation_observation'and study.get('complete')is True and study.get('id')==name and
        study.get('original_native_execution_verified')is False,'actual_tail_study')
    quantities=c.partition(condition,partial,tail);training=original['training_binding'];kind=training.get('provenance_kind','direct_training_v1')
    need(kind=='direct_training_v1'and
        type(training['training_complete'])is bool and type(lock['training_native_execution_verified'])is bool,'training_scope')
    captured=kind!='retained_training_payload_v1'
    need(lock['training_complete']is training['training_complete']and lock['training_native_execution_verified']is captured and
        lock['calibration_complete']is False and lock['classifier_accepted_before_test']is False and lock['diagnostic_evaluation']is True and
        type(lock['threshold'])in(int,float)and lock['threshold']==partial['calibration']['threshold']==condition['threshold']==1.,'unchanged_diagnostic_lock')
    need(lock['parent_native_manifest_sha256']==training['native_pointer']['manifest_sha256']and
        lock['parent_analysis_manifest_sha256']==training['analysis_pointer']['manifest_sha256'],'original_training_pointer_lineage')
    need(archive['kind']=='axone_network_archive'and archive['training_attested']is False and archive['dynamic_checkpoint']is False and
        archive['physical_identity']==lock['identity']and archive['lineage']['run_id']==name and
        archive['lineage']['parent_training_manifest_sha256']==lock['parent_native_manifest_sha256']and
        archive['lineage']['parent_training_analysis_sha256']==lock['parent_analysis_manifest_sha256'],'frozen_graph_lineage')
    need(original['frequency_hz']==corpus['frequency_hz']==lock['identity']['frequency_hz']==20000,'physical_frequency')
    return dict(case_id=name,training_complete=training['training_complete'],training_native_execution_verified=captured,
        training_parent_provenance=kind,classifier_accepted=False,diagnostic_evaluation=True,quantities=quantities)

def read_parent(data,references,adapter,codec,full=True):
    """Read one real four-pointer composite; full=True is mandatory at admission."""
    data=Path(data).resolve(strict=True);need(set(references)==set(REFS),'four_pointer_set')
    proofs={k:c.pointer(data,references[k],adapter,role,full=full)for k,role in zip(REFS,ROLES)}
    native=proofs['tail_native_pointer'];folder=c.member(data,native['attempt_relative'])
    result_ref=member_record(data,native,folder/'result.json');result=c.read(folder/'result.json');name=result['case_id']
    need(result.get('kind')=='axone_retained_main_native_result'and result.get('compiled_root_commit')==c.TAIL and
        name in c.universe()[:10]and result['training_executed']is False and result['calibration_executed']is False,'actual_tail_native_result')
    study_folder=folder/'native-gate/native/AxoneRetainedMainEvaluation'/name;study_ref=member_record(data,native,study_folder/'study.json');study=c.read(study_folder/'study.json')
    artifacts=study['artifacts'];need(len({r['path']for r in artifacts})==len(artifacts),'unique_tail_artifacts')
    refs={}
    for key,base in [('evaluation_archive','post-cal-archive.json'),('pre_test_lock','pre-test-lock.json'),('evaluation_corpus','corpus.json'),
        ('continuation_configuration','condition.json'),('original_configuration','original-condition.json'),('copied_partial_analysis','partial-analysis.json')]:
        selected=[r for r in artifacts if r['path']in(base,base+'.zlib')];need(len(selected)==1,'required_tail_member:'+base)
        refs[key]=member_record(data,native,study_folder/selected[0]['path'],selected[0])
    decoded={k:document(data,native,ref,codec)for k,ref in refs.items()};condition=decoded['continuation_configuration'];original=decoded['original_configuration']
    partial_path=c.member(data,proofs['partial_analysis_pointer']['attempt_relative'])/'result.json';tail_path=c.member(data,proofs['tail_analysis_pointer']['attempt_relative'])/'result.json'
    partial_ref=member_record(data,proofs['partial_analysis_pointer'],partial_path);tail_ref=member_record(data,proofs['tail_analysis_pointer'],tail_path)
    partial=c.read(partial_path);tail=c.read(tail_path)
    need(decoded['copied_partial_analysis']==partial and partial_ref['raw_sha256']==refs['copied_partial_analysis']['raw_sha256']and
        c.record(partial_path)=={k:condition['partial_analysis_result'][k]for k in('bytes','sha256')},'same_partial_analysis')
    for key,requested in [('original_native_pointer',condition['original_native_pointer']),('partial_analysis_pointer',condition['partial_analysis_pointer'])]:
        need(all(references[key][k]==requested[k]for k in('archive_relative','bytes','sha256')),'condition_pointer_binding')
    need(partial['native_pointer_sha256']==references['original_native_pointer']['sha256']and tail['source_commit']==c.TAIL and
        all(tail[field]['sha256']==references[key]['sha256']for field,key in [('native_pointer','tail_native_pointer'),('partial_pointer','partial_analysis_pointer'),('original_native_pointer','original_native_pointer')]),'same_original_prefix_and_tail')
    for old_key,new_key in [('post_cal_archive','evaluation_archive'),('pre_test_lock','pre_test_lock')]:
        old=condition[old_key];c.artifact_member(data,proofs['original_native_pointer'],old)
        need(all(old[k]==refs[new_key][k]for k in('raw_bytes','raw_sha256','stored_bytes','stored_sha256')),'byte_identical_original_model')
    for ref,source_ref in [(refs['original_configuration'],condition['original_configuration_record']),(refs['evaluation_corpus'],original['corpus_record'])]:
        need(type(source_ref.get('canonical_lf_bytes'))is int,'source_record_shape')
        path=c.member(data,ref['data_relative_path']);raw=codec.payload(path.parent,dict(ref,path=path.name)).replace(b'\r\n',b'\n')
        # Native JSON copies may use Qt formatting; their parsed values must
        # equal the exact published frozen source, not a byte-format guess.
        source=c.source_document(c.SDKS/c.TAIL[:8],source_ref)
        need(json.loads(raw)==source,'published_original_input')
    summary=semantic(condition,original,partial,tail,decoded['pre_test_lock'],decoded['evaluation_archive'],decoded['evaluation_corpus'],study)
    training=original['training_binding'];training_proofs={}
    for key,role in [('native_pointer','accepted_native'),('analysis_pointer','analysis')]:
        training_proofs[key]=c.pointer(data,training[key],adapter,role,full=full)
    training_analysis_path=c.member(data,training_proofs['analysis_pointer']['attempt_relative'])/'result.json';training_analysis=c.read(training_analysis_path)
    need(c.record(training_analysis_path)=={k:training['training_analysis'][k]for k in('bytes','sha256')}and
        training_analysis.get('kind')=='axone_main_training_analysis'and training_analysis.get('analysis_complete')is True and training_analysis.get('native_execution_verified')is True and
        training_analysis.get('case_id')==name and training_analysis.get('input_manifest_sha256')==training['native_pointer']['manifest_sha256'],'independent_original_training_analysis')
    refs.update(evaluation_native_study=study_ref,evaluation_analysis_result=tail_ref,partial_analysis_result=partial_ref,evaluation_native_result=result_ref)
    return dict(summary=summary,artifacts=refs,pointers=references,proofs=proofs,condition=condition,original=original,partial=partial,tail=tail,
        lock=decoded['pre_test_lock'],archive=decoded['evaluation_archive'],corpus=decoded['evaluation_corpus'],study=study,
        training_proofs=training_proofs,full_archive_inventories_verified=full)

def binding(context,catalog_reference):
    """Build a declaration; caller must also verify the real complete catalog."""
    reference_contract(catalog_reference);name=context['summary']['case_id'];refs=context['artifacts'];pointers=context['pointers']
    value=dict(kind='axone_robustness_frozen_parent_binding',schema_version=2,evidence_kind=EVIDENCE,model_id=name,source_family='P4',span_ms=100,
        classifier_accepted_before_test=False,evaluation_native_pointer=pointers['tail_native_pointer'],evaluation_analysis_pointer=pointers['tail_analysis_pointer'],
        **{k:refs[k]for k in('evaluation_archive','pre_test_lock','evaluation_corpus','evaluation_native_study','evaluation_analysis_result')},
        retained_parent_evidence=dict(kind='axone_retained_main_p6_parent_evidence',schema_version=1,original_root_commit=c.ORIGINAL,continuation_root_commit=c.TAIL,
            original_native_execution_verified=False,composite_native_execution_verified=False,new_tail_native_execution_verified=True,original_runtime_uncertainty_preserved=True,
            pointers=pointers,completed_main_catalog=catalog_reference,**{k:refs[k]for k in('continuation_configuration','original_configuration','copied_partial_analysis','partial_analysis_result','evaluation_native_result')}))
    shape(value);return value

def input_adapter():
    """Pin the archive family independently of the current output sealer."""
    path=c.CTL/'qualified-science234-source-01/Seal-Server15Attempt.py'
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    published=subprocess.check_output([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',r'C:\Projects\nmsdk-axone-timelearner',
        'show','2d04f864c50668c291dc60a165a0fe94d2f7835a:'+h.SCRIPTS+'Seal-Server15Attempt.py'],creationflags=0x08000000)
    need(path.read_bytes().replace(b'\r\n',b'\n')==published,'published_input_adapter')
    return h.load('P7_retained_parent_input_archive',path)

def catalog_case(value,name,pointers):
    """Use an explicitly typed full catalogue; never admit a progress snapshot."""
    import accounted_parent_catalog as accounted
    if value.get('kind') == accounted.KIND:
        row=accounted.selected(value,name)
        need(row['evidence_kind']=='retained_composite','selected_accounted_composite')
        selected=[row['retained_outcome']]
    else:
        c.inventory(value);selected=[r for r in value['cases']if r['case_id']==name]
    need(len(selected)==1 and selected[0]['evidence_kind']=='retained_composite'and
        {k:selected[0]['references'][k]for k in REFS}==pointers,'selected_catalog_parent')
    return selected[0]

def admitted_outcome(row,context,p7corpus):
    """Join observations and the physical model; never manufacture P6 analysis."""
    summary=context['summary'];partial=context['partial'];tail=context['tail']
    need(row['case_id']==summary['case_id']and row['source_training_complete']is summary['training_complete']and
        row['source_training_native_execution_verified']is summary['training_native_execution_verified']and
        row['training_parent_provenance']==summary['training_parent_provenance']and row['classifier_accepted_before_test']is False and
        row['diagnostic_evaluation']is True and row['calibration']==partial['calibration']and row['quantities']==summary['quantities']and
        row['independent_counts']==tail['independent_counts']and row['historical_counts']==tail['historical_counts']and
        row['actual_windows']==283 and row['actual_samples']==283*30001,'same_catalog_outcomes')
    source=context['original']['corpus_record'];expected=dict(workspace_path=source['workspace_path'],bytes=source['canonical_lf_bytes'],sha256=source['canonical_lf_sha256'])
    need(p7corpus['span_ms']==100 and p7corpus['frequency_hz']==20000 and p7corpus['parent_corpus_record']==expected and
        p7corpus['nominal_target_exact']==context['corpus']['target']and
        p7corpus['historical_matrix_exact']==context['corpus']['historical_matrix'],'exact_P7_corpus')
    from robustness_parent_corpus import validate
    validate(c.member(c.SDKS/c.TAIL[:8],source['workspace_path']).read_bytes(),p7corpus,context['corpus'])

def admit(data,declaration,p7corpus,output_adapter,codec):
    """Full actual admission; no file creation or model execution."""
    shape(declaration);data=Path(data).resolve(strict=True);evidence=declaration['retained_parent_evidence'];adapter=input_adapter()
    handoff=catalog_handoff(data,evidence['completed_main_catalog'],output_adapter,adapter)
    catalog_proof=c.pointer(data,evidence['completed_main_catalog']['pointer'],output_adapter,'analysis',full=False)
    catalog_path=c.member(data,catalog_proof['attempt_relative'])/'result.json';before=c.record(catalog_path)
    value=c.read(catalog_path);row=catalog_case(value,declaration['model_id'],evidence['pointers'])
    context=read_parent(data,evidence['pointers'],adapter,codec,full=True)
    need(binding(context,evidence['completed_main_catalog'])==declaration,'exact_derived_binding')
    admitted_outcome(row,context,p7corpus)
    need(c.record(catalog_path)==before,'catalog_changed_during_admission')
    paths={}
    all_proofs={**context['proofs'],'original_training_native_pointer':context['training_proofs']['native_pointer'],
        'original_training_analysis_pointer':context['training_proofs']['analysis_pointer']}
    all_refs={**context['pointers'],'original_training_native_pointer':context['original']['training_binding']['native_pointer'],
        'original_training_analysis_pointer':context['original']['training_binding']['analysis_pointer']}
    for key,proof in all_proofs.items():
        paths[key]=c.member(data,all_refs[key]['archive_relative']);paths[key+'_manifest']=c.member(data,proof['manifest_relative'])
    paths.update(completed_main_catalog_pointer=c.member(data,evidence['completed_main_catalog']['pointer']['archive_relative']),
        completed_main_catalog_manifest=c.member(data,catalog_proof['manifest_relative']),completed_main_catalog_result=catalog_path)
    controls=handoff['control_records']
    for i,control in (controls.items() if isinstance(controls,dict) else enumerate(controls)):
        paths['completed_main_control_'+str(i)]=Path(control['path'])
    for i,control in enumerate(handoff.get('authority_evidence_records',[])):paths['main_authority_evidence_'+str(i)]=Path(control['path'])
    for key,ref in context['artifacts'].items():paths[key]=c.member(data,ref['data_relative_path'])
    for key,ref in [('original_post_cal_archive',context['condition']['post_cal_archive']),('original_pre_test_lock',context['condition']['pre_test_lock'])]:
        paths[key]=c.member(data,ref['data_relative_path'])
    paths['original_training_analysis_result']=c.member(data,context['original']['training_binding']['training_analysis']['data_relative_path'])
    for key,ref in [('published_original_configuration',context['condition']['original_configuration_record']),('published_original_corpus',context['original']['corpus_record'])]:
        paths[key]=c.member(c.SDKS/c.TAIL[:8],ref['workspace_path'])
    parents=dict(native_pointer=paths['tail_native_pointer'],native=context['proofs']['tail_native_pointer'],
        analysis_pointer=paths['tail_analysis_pointer'],analysis=context['proofs']['tail_analysis_pointer'],
        trained=context['summary']['training_complete'],calibration_confirmed=False,evidence_kind=EVIDENCE,
        original_native_execution_verified=False,composite_native_execution_verified=False,new_tail_native_execution_verified=True,
        original_runtime_uncertainty_preserved=True,additional_external_inputs=paths,completed_main_handoff=handoff)
    return context['lock'],context['archive'],parents
