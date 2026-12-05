"""Verify one real main P6 native archive and its complete Train lineage."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import traceback


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def analyze(data,pointer,seal,output):
    h=load('main_eval_lineage',Path(__file__).with_name('main_evaluation_lineage.py'))
    h.need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','main_eval_server15_required')
    data,_,_=seal.root_identity(data,h.ARCHIVE);output=output.resolve()
    h.need(output.is_relative_to(data/'Experiments') and not output.exists(),'main_eval_fresh_analysis_required');output.mkdir()
    result={'kind':'axone_main_evaluation_analysis','schema_version':1,'analysis_complete':False,
        'model_executed':False,'native_execution_verified':False,'classification_evaluated':False,'scientific_verdict':None,
        'producer_sha256':h.sha(Path(__file__).read_bytes())}
    try:
        native=h.native_case(data,pointer,seal,'evaluation');source,declared=h.checked_source(native);case_id=native['case_id']
        for name in ('Analyze-Server15MainEvaluation.py','main_evaluation_lineage.py','main_evaluation_audit.py',
                     'main_training_audit.py','generate_main_axone_evaluation_source.py','Analyze-Server15CanonicalStudy.py','Seal-Server15Attempt.py',
                     'bind_main_axone_evaluation.py','main_recovered_evaluation.py','main_retained_training_parent.py',
                     'main_recovered_training.py','main_physical_recovery.py'):
            h.need(h.SCRIPTS+name in declared,'main_eval_reader_not_preregistered:'+name)
        for name in ('Analyze-Server15MainEvaluation.py','main_evaluation_lineage.py'):
            h.need(Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n')==
                (source/(h.SCRIPTS+name)).read_bytes().replace(b'\r\n',b'\n'),'main_eval_reader_differs_from_declared_source')
        h.need(Path(seal.__file__).read_bytes().replace(b'\r\n',b'\n')==
            (source/(h.SCRIPTS+'Seal-Server15Attempt.py')).read_bytes().replace(b'\r\n',b'\n'),'main_eval_sealer_differs_from_declared_source')
        codec=h.load('main_eval_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        checker=h.load('main_eval_frames',source/(h.SCRIPTS+'main_evaluation_audit.py'))
        graphs=h.load('main_eval_graphs',source/(h.SCRIPTS+'main_training_audit.py'))
        generator=h.load('main_eval_configuration',source/(h.SCRIPTS+'generate_main_axone_evaluation_source.py'))
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        index_path=h.BASE+'P6/main-axone-evaluation-index.json'
        h.need(index_path in declared,'main_eval_selector_not_declared');selector=h.read(source/index_path)
        h.need(selector['kind']=='axone_main_evaluation_index' and selector['runtime_execution_allowed'] is True,'main_eval_selector_unbound')
        config=h.source_document(source,declared,selector['configurations'][case_id])
        condition=h.source_document(source,declared,config['source_condition_record']);corpus=h.source_document(source,declared,config['corpus_record'])
        generator.validate(config,condition,corpus);binding=config['training_binding']
        binder=h.load('main_eval_bound_parent',source/(h.SCRIPTS+'bind_main_axone_evaluation.py'))
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_evaluation import lineage_parents
        resolved=binder.bound_parent(source,data,case_id,binding,seal)
        retained_parent=binding.get('provenance_kind')=='retained_training_payload_v1'
        training_native_verified=not retained_parent
        parent=resolved['parent'];analysis=resolved['analysis']
        archive_raw=resolved['archive_raw'];training_raw=resolved['training_raw']
        learned=json.loads(archive_raw);trained=json.loads(training_raw)
        h.need(resolved['source_isi_s']==corpus['target']['isi_s'] and
            binding['source_input_fingerprint_sha256']==condition['input_fingerprint_sha256']==
                learned['lineage']['source_input_fingerprint_sha256'],'main_eval_parent_outcome_binding_changed')
        analysis_path=h.member(data,binding['training_analysis']['data_relative_path'])
        training_manifest,training_analysis_manifest=lineage_parents(binding)
        folder=native['gate']/'native-gate/native/AxoneMainEvaluation'/case_id;study=h.read(folder/'study.json')
        records={r['path']:r for r in study['artifacts']}
        h.need(len(records)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*records},'main_eval_artifact_inventory')
        for record in records.values():codec.payload(folder,record)
        def raw(name):
            key=name if name in records else name+'.zlib';h.need(key in records,'main_eval_missing_payload:'+name);return codec.payload(folder,records[key])
        def document(name):return json.loads(raw(name))
        h.need(document('condition.json')==config and document('input-condition.json')==condition and document('corpus.json')==corpus and
            document('training-inputs.json')==binding and raw('source-archive.json')==archive_raw and raw('source-training.json')==training_raw and
            raw('source-training-analysis.json')==analysis_path.read_bytes(),'main_eval_executed_input_copy_changed')
        h.need(study['kind']=='axone_main_evaluation_observation' and study['id']==case_id and study['complete'] is True and
            study['classification_evaluated'] is True and study['training_attestation_transferred'] is False and
            study['parent_native_manifest_sha256']==parent['pointer']['manifest']['sha256'] and
            study['parent_analysis_manifest_sha256']==analysis['pointer']['manifest']['sha256'] and
            study['source_training_state']==binding['training_state'] and study['cold_target_replay_all_samples_equal'] is True and
            study['independent_test_windows']==257 and study['historical_windows']==8 and study['logger_system_mask']==4294967291 and
            study['logger_debug_enabled'] is True,'main_eval_native_study_scope_changed')
        imported=document('imported-identity.json');lock=document('pre-test-lock.json');evaluated=document('evaluation-archive.json')
        h.need(imported==learned['physical_identity'] and lock['identity']==evaluated['physical_identity'] and
            lock['parent_native_manifest_sha256']==parent['pointer']['manifest']['sha256'] and
            lock['parent_analysis_manifest_sha256']==analysis['pointer']['manifest']['sha256'],'main_eval_import_or_lock_binding')
        h.need(evaluated['lineage']['parent_training_manifest_sha256']==training_manifest and
            evaluated['lineage']['parent_training_analysis_sha256']==training_analysis_manifest,
            'main_eval_reconstruction_cannot_replace_training_lineage')
        if binding.get('provenance_kind')=='physical_reconstruction_v1':
            h.need(study['training_parent_provenance']=='physical_reconstruction_v1' and
                study['original_training_native_manifest_sha256']==training_manifest and
                study['original_training_analysis_manifest_sha256']==training_analysis_manifest,
                'main_eval_missing_recovered_parent_provenance')
        if retained_parent:
            h.need(study['training_parent_provenance']=='retained_training_payload_v1' and
                study['source_training_native_execution_verified'] is False and
                study['diagnostic_due_to_parent_capture'] is True and
                study['original_training_native_manifest_sha256']==training_manifest and
                study['original_training_analysis_manifest_sha256']==training_analysis_manifest,
                'main_eval_missing_retained_parent_provenance')
        frames=checker.audit_frames(folder,records,study['index'],corpus,document('calibration.json'),imported,lock['identity'],
            study['evaluation_threshold'],codec,canonical,legacy_label_correction=False)
        h.need(study['actual_source_presentations']==study['complete_sample_windows']==frames['actual_windows'] and
            study['calibration_presentations']==frames['actual_windows']-266<=51 and lock['threshold']==study['evaluation_threshold'],
            'main_eval_actual_window_count_or_threshold')
        accepted=checker.audit_acceptance(study,lock,binding['training_complete'],frames['calibration'],
            training_native_verified=training_native_verified)
        archive_checks=[];case={'source_isi_s':corpus['target']['isi_s']}
        for archive,physical in [(learned,frames['initial_physical']),(evaluated,frames['first_test_physical'])]:
            graph={'final_identity':physical['identity'],'final_tree':physical['tree_model_identity'],'final_receiver':physical['receiver_model_identity']}
            archive_checks.append(graphs.audit_archive(archive,training_raw,graph,case,canonical))
        # Do not publish success until the final input-integrity check passes.
        for resolved,is_native in [(native,True),(analysis,False)]+([] if retained_parent else [(parent,True)]):
            h.verified_pointer(data,resolved['pointer_path'],seal,is_native)
        if binding.get('provenance_kind') in ('physical_reconstruction_v1','retained_training_payload_v1'):
            binder.bound_parent(source,data,case_id,binding,seal)
        result.update(analysis_complete=True,native_execution_verified=True,classification_evaluated=True,case_id=case_id,
            native_manifest_sha256=native['pointer']['manifest']['sha256'],parent_native_manifest_sha256=parent['pointer']['manifest']['sha256'],
            parent_analysis_manifest_sha256=analysis['pointer']['manifest']['sha256'],source_input_fingerprint_sha256=condition['input_fingerprint_sha256'],
            source_training_complete=binding['training_complete'],source_training_state=binding['training_state'],
            source_training_native_execution_verified=training_native_verified,diagnostic_due_to_parent_capture=retained_parent,
            training_parent_provenance=binding.get('provenance_kind','direct_training_v1'),
            original_training_native_manifest_sha256=training_manifest,
            original_training_analysis_manifest_sha256=training_analysis_manifest,
            classifier_accepted_before_test=accepted,diagnostic_evaluation=not accepted,archive_checks=archive_checks,
            **{k:v for k,v in frames.items() if k not in ('initial_physical','first_test_physical')})
    except Exception:result.update(error=traceback.format_exc())
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','native_execution_verified','case_id','independent_counts','error')}))
    return 0 if result['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--archive-adapter-sha256',required=True);a=p.parse_args();sys.dont_write_bytecode=True
    if hashlib.sha256(a.archive_adapter.read_bytes()).hexdigest()!=a.archive_adapter_sha256:raise RuntimeError('main_eval_sealer_changed')
    return analyze(a.data_root,a.gate_pointer,load('main_eval_standard_archive',a.archive_adapter),a.output)


if __name__=='__main__':raise SystemExit(main())
