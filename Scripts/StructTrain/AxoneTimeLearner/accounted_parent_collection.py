"""Collect actual closed P6 metadata, retaining an explicit incomplete310 inventory.

No model, numerical trace audit or full raw-archive reader is run. Existing
accepted scientific readers remain authoritative; metadata and stored model
members are rechecked. Full selected-parent verification is still mandatory
before Native P7. A live queue is never turned into a completed catalogue.
"""
import copy
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import accounted_parent_catalog as catalogue
import main_evaluation_lineage as lineage
import bind_robustness_batches as bindings
import robustness_parent_corpus as corpus_reader

LOCAL_ROOT = '41f4f1c4632c520791c84e19d747b8e751b0d879'
LOCAL_CLOSEOUT = Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\local-p6-final-readback-175-01\final-readback.json')
JOIN = catalogue.legacy.CTL/'retained-main235-catalog-join-01/result.json'
CAPSULE_INDEX = Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\postcal-binding367-source-01\capsules\index.json')
CAPSULE_RECORD = dict(bytes=1563,sha256='addbb252cfbf4cfb11ca0106eca56f11154b56a124c58d31dc5cf5e38ae54888')


def need(value, reason):
    if not value:
        raise ValueError('accounted_parent_collection_'+reason)


def read(path,maximum=16*1024**2):return catalogue.read(path,maximum)


def reference(path):return dict(path=str(path),**catalogue.legacy.record(path))


def bound_identity(data, proof, path):
    path = Path(path);folder = catalogue.legacy.member(data,proof['attempt_relative'])
    need(path.is_relative_to(folder),'identity_member_scope')
    value = catalogue.legacy.record(path)
    need(0 < value['bytes'] <= 16*1024**2,'identity_metadata_size')
    manifest = read(catalogue.legacy.member(data,proof['manifest_relative']),64*1024**2)
    need(manifest['files'][path.relative_to(folder).as_posix()] == value,'identity_member_bytes')
    return dict(data_relative_path=path.relative_to(data).as_posix(),encoding='identity',
        raw_bytes=value['bytes'],stored_bytes=value['bytes'],raw_sha256=value['sha256'],stored_sha256=value['sha256'])


class Collector:
    def __init__(self,data,adapter,codec,inputs,on_progress=None):
        self.data = Path(data).resolve(strict=True);self.adapter = adapter;self.codec = codec;self.inputs = inputs
        self.contexts = {};self.records = [];self.on_progress = on_progress

    def notify(self,stage,rows):
        if self.on_progress is not None:
            self.on_progress(dict(stage=stage,ready_parents=len(rows),last_model_id=rows[-1]['model_id'] if rows else None,
                required_parents=310,global_P7_dispatch_admitted=False,models_executed=False))

    def pointer(self,path,role):
        ref = catalogue.legacy.pointer_ref(self.data,Path(path))
        proof = catalogue.archive_pointer(self.data,ref,self.adapter,role,full=False)
        return ref,proof

    def context(self,native,protocol):
        runtime = read(native['gate']/'runtime.json');source = Path(runtime['windows_source_root'])
        key = str(source)
        if key not in self.contexts:
            checked,declared = lineage.checked_source(dict(native,protocol=protocol))
            self.contexts[key] = dict(source=checked,declared=declared,source_records=protocol['source_records'],closure=runtime['source_closure'])
        result = self.contexts[key]
        need(result['source_records'] == protocol['source_records'] and result['closure'] == runtime['source_closure'],'same_declared_source')
        return result

    def direct(self,name,family,native_path,analysis_path):
        native_ref,native = self.pointer(native_path,'accepted_native')
        analysis_ref,analysis = self.pointer(analysis_path,'analysis')
        folder = catalogue.legacy.member(self.data,native['attempt_relative'])
        actual = read(folder/'result.json');bound_identity(self.data,native,folder/'result.json')
        prefix = ('P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/' if family=='P4' else
                  'P6AllSpansLocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/')
        need(actual['complete'] is True and actual['native_checks_passed'] is True and actual['expected_cases'] == 1 and
             actual['selected_test_id'] == prefix+name,'actual_single_native_case')
        runtime = read(folder/'runtime.json');bound_identity(self.data,native,folder/'runtime.json')
        need(runtime['source_closure']['root']['head'] == (catalogue.legacy.MAIN if family=='P4' else LOCAL_ROOT),'actual_runtime_origin')
        protocol = read(folder/'source-protocol.json');bound_identity(self.data,native,folder/'source-protocol.json')
        context = self.context(dict(gate=folder),protocol)
        xml = folder/'native-gate/native.xml';bound_identity(self.data,native,xml)
        cases = list(ET.parse(xml).iter('testcase'))
        need(len(cases) == 1 and cases[0].get('classname')+'.'+cases[0].get('name') == prefix+name and
             cases[0].get('status') == 'run' and cases[0].get('result') == 'completed' and
             not list(cases[0].iter('failure')) and not list(cases[0].iter('skipped')),'actual_single_junit_case')
        analysis_folder = catalogue.legacy.member(self.data,analysis['attempt_relative'])
        result_path = analysis_folder/'result.json'
        result_ref = bound_identity(self.data,analysis,result_path);result = read(result_path)
        producer = context['source']/(lineage.SCRIPTS+('Analyze-Server15MainEvaluation.py' if family=='P4' else 'Analyze-Server15AllSpanLocalEvaluation.py'))
        need(result['producer_sha256'] == hashlib.sha256(producer.read_bytes()).hexdigest(),'actual_reader_producer')
        label = 'AxoneMainEvaluation' if family=='P4' else 'AxoneAllSpansLocalM4Evaluation'
        study_folder = folder/'native-gate/native'/label/name
        study_path = study_folder/'study.json';study_ref = bound_identity(self.data,native,study_path);study = read(study_path)
        need(study['id'] == name and study['complete'] is True,'actual_study')
        members = {row['path']:row for row in study['artifacts']}
        need(len(members) == len(study['artifacts']),'unique_study_artifacts')
        def artifact(base):
            choices = [row for key,row in members.items() if key in (base,base+'.zlib')]
            need(len(choices) == 1,'unique_artifact_'+base);row = copy.deepcopy(choices[0])
            ref = dict(data_relative_path=(study_folder/row['path']).relative_to(self.data).as_posix(),
                **{key:row[key] for key in ('encoding','stored_bytes','stored_sha256','raw_bytes','raw_sha256')})
            catalogue.legacy.artifact_member(self.data,native,ref)
            return ref
        bound = dict(kind='axone_robustness_frozen_parent_binding',schema_version=1,model_id=name,source_family=family,
            span_ms=catalogue.expected_parents()[name][1],classifier_accepted_before_test=result['classifier_accepted_before_test'],
            evaluation_native_pointer=native_ref,evaluation_analysis_pointer=analysis_ref,evaluation_native_study=study_ref,
            evaluation_analysis_result=result_ref,evaluation_archive=artifact('evaluation-archive.json'),
            pre_test_lock=artifact('pre-test-lock.json'),evaluation_corpus=artifact('corpus.json'))
        locked = catalogue.metadata(self.data,native,bound['pre_test_lock'],self.codec)
        corpus = catalogue.metadata(self.data,native,bound['evaluation_corpus'],self.codec)
        corpus_reader.registered(context['source'],context['declared'],self.inputs[bound['span_ms']]['corpus'],corpus)
        # This checks Train provenance from the real sealed P6 analysis/lock,
        # without repeating its CSV audit or claiming a new Train.
        reader = lineage.load('collection_P7_parent_reader',Path(__file__).with_name('Analyze-Server15RobustnessBatch.py'))
        reader.training_provenance(family,result,study,locked)
        row = catalogue.direct_row(bound,result,locked)
        self.records.extend((reference(native_path),reference(analysis_path),reference(result_path)))
        return row

    def sources_unchanged(self):
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        for item in self.contexts.values():
            need(source_closure(item['source']) == item['closure'],'source_changed_during_collection')
        for ref in self.records:
            need(catalogue.legacy.record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')},'closed_input_changed')


def progress(rows,queue):
    expected = catalogue.expected_parents();ids = [r['model_id'] for r in rows]
    need(len(ids) == len(set(ids)) and set(ids) <= set(expected),'unique_known_ready_rows')
    for row in rows:catalogue.row_shape(row)
    return dict(kind='axone_accounted_parent_inventory_progress',schema_version=1,analysis_complete=True,
        required_parent_count=310,ready_parent_count=len(rows),pending_parent_ids=sorted(set(expected)-set(ids)),
        parents=sorted(copy.deepcopy(rows),key=lambda r:r['model_id']),all_parent_models_accounted=False,
        p6_full_numeric_completion=False,p7_matrix_admitted=False,p7_computations_executed=False,
        models_executed_by_reader=False,training_repeated=False,scientific_matrix_complete=False,
        observed_main_queue_finished=queue['finished'],selected_parent_still_requires_full_archive_verification=True)


def collect_ready(collector,queue,local_closeout):
    """Snapshot ready parents only; concurrent Native may keep running unchanged."""
    import peer_main_pipeline_queue as scheduling
    import retained_p7_parent as composite
    import retained_postcal_p7_parent as postcal
    import retained_postcal_import as imported
    from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
    data = collector.data;rows = []
    plan = read(Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange\Control\peer-main-queue-v1\plan.json'),1024**2)
    scheduling.validate_rows(plan,queue['groups'])
    need(queue['authority_implementation_commit'] == catalogue.AUTHORITY and queue['compiled_root_commit'] == catalogue.legacy.MAIN and
         queue['training_repeated'] is False and queue['original_g00_repeated'] is False,'actual_queue_scope')
    for group in queue['groups']:
        if group['phase'] != 'complete':continue
        ref = group['finalizer'];need(catalogue.legacy.record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')},'closed_finalizer_bytes')
        final = read(ref['path'],1024**2)
        scheduling.reader_closed(plan,group['group_ordinal'],group['execution_node'],final,group['finalizer_owned_job'])
        collector.records.append(copy.deepcopy(ref))
        collector.notify('closed_main_g'+str(group['group_ordinal']),rows)
        for case in final['cases']:
            native = catalogue.legacy.member(data,case['native_pointer']['archive_relative'])
            analysis = catalogue.legacy.member(data,case['analysis_pointer']['archive_relative'])
            for path,key in ((native,'native_pointer'),(analysis,'analysis_pointer')):
                need(catalogue.legacy.record(path) == {k:case[key][k] for k in ('bytes','sha256')},'finalizer_pointer_bytes')
            rows.append(collector.direct(case['case_id'],'P4',native,analysis))
            collector.notify('closed_main_g'+str(group['group_ordinal']),rows)
    need(local_closeout['kind'] == 'axone_local_p6_fifty_condition_selected_metadata_closeout' and
         local_closeout['local_fifty_condition_matrix_complete'] is True,'actual_local_fifty_closeout')
    local = local_closeout['matrix']['cases']
    need(len(local) == 50 and {r['case_id'] for r in local} == {n for n,(f,_) in catalogue.expected_parents().items() if f=='P5'},'all_fifty_local')
    for case in local:
        for key in ('native_pointer','analysis_pointer'):
            ref = case[key];need(catalogue.legacy.record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')},'local_pointer_bytes')
        rows.append(collector.direct(case['case_id'],'P5',Path(case['native_pointer']['path']),Path(case['analysis_pointer']['path'])))
        collector.notify('local_fifty',rows)
    joined = read(JOIN,1024**2);need(joined['finished'] is True and joined['complete'] is True,'actual_composite_join')
    need([r['case_id'] for r in joined['cases']] == catalogue.legacy.universe()[:10],'all_ten_composites')
    adapter = composite.input_adapter()
    for saved in joined['cases']:
        refs = {key:saved['references'][key] for key in composite.REFS}
        context = composite.read_parent(data,refs,adapter,collector.codec,full=False)
        for proof in context['proofs'].values():
            need(catalogue.legacy.record(catalogue.legacy.member(data,proof['manifest_relative'])) == proof['manifest'],'actual_composite_manifest')
        rows.append(catalogue.composite_metadata_row(context))
        collector.notify('retained_g00',rows)
    need(catalogue.legacy.record(CAPSULE_INDEX) == CAPSULE_RECORD,'unchanged_saved_capsule_index')
    index = read(CAPSULE_INDEX,1024**2)
    need(len(index['cases']) == 10,'ten_saved_postcal_bindings')
    policy = read(imported.actual(postcal.POLICY))
    for item in index['cases']:
        path = CAPSULE_INDEX.parent/item['name'];need(catalogue.legacy.record(path) == {k:item[k] for k in ('bytes','sha256')},'saved_binding_capsule_bytes')
        binding = read(path,8*1024**2)['binding'];postcal.shape(binding)
        context = imported.read_parent(data,binding['retained_postcal_parent_evidence']['state'],policy,canonical,full=False)
        need(context['native_reference'] == binding['evaluation_native_pointer'] and context['numeric_reference'] == binding['evaluation_analysis_pointer'],
             'same_actual_postcal_pointers')
        for key,base in (('evaluation_archive','evaluation-archive.json'),('pre_test_lock','pre-test-lock.json'),('evaluation_corpus','corpus.json')):
            need(context['artifacts'][base] == binding[key],'same_actual_postcal_artifact')
        postcal.cold_admission(data,context['state'],collector.adapter)
        rows.append(catalogue.postcal_row(binding))
        collector.notify('retained_postcal_g06',rows)
    collector.sources_unchanged()
    return progress(rows,queue)
