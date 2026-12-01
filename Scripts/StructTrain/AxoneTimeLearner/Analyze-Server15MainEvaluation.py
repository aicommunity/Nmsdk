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
                     'main_training_audit.py','generate_main_axone_evaluation_source.py','Analyze-Server15CanonicalStudy.py','Seal-Server15Attempt.py'):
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
        parent=h.native_case(data,h.member(data,binding['native_pointer']['archive_relative']),seal,'training',case_id)
        h.bound_pointer(data,binding['native_pointer'],parent)
        analysis=h.training_analysis(data,h.member(data,binding['analysis_pointer']['archive_relative']),seal,parent)
        h.bound_pointer(data,binding['analysis_pointer'],analysis)
        parent_folder=parent['gate']/'native-gate/native/AxoneMainTraining'/case_id
        parent_study=h.read(parent_folder/'study.json');parent_records={r['path']:r for r in parent_study['artifacts']}
        h.need(parent_study['complete'] is True and parent_study['id']==case_id and
            analysis['result']['source_domain']['source_isi_s']==corpus['target']['isi_s'],'main_eval_parent_training_changed')
        def parent_record(name):
            key=name if name in parent_records else name+'.zlib';h.need(key in parent_records,'main_eval_missing_parent_payload:'+name);return parent_records[key]
        archive_raw=h.bound_payload(data,binding['archive'],parent_folder,parent_record('learned-archive.json'),codec)
        training_raw=h.bound_payload(data,binding['training_report'],parent_folder,parent_record('training.json'),codec)
        trained=json.loads(training_raw);learned=json.loads(archive_raw);checked=analysis['result']['training']
        h.need(binding['training_complete'] is trained['training_complete'] is checked['exact'] and
            binding['training_state']==trained['state']==checked['state'] and
            binding['training_presentations']==trained['actual_presentations']==checked['presentations'] and
            binding['source_input_fingerprint_sha256']==condition['input_fingerprint_sha256']==
                learned['lineage']['source_input_fingerprint_sha256'] and learned['sha256']==analysis['result']['archive']['sha256'],
            'main_eval_parent_outcome_binding_changed')
        analysis_record=binding['training_analysis'];analysis_path=h.member(data,analysis_record['data_relative_path'])
        h.need(analysis_path==analysis['folder']/'result.json' and analysis_path.stat().st_size==analysis_record['bytes'] and
            h.sha(analysis_path.read_bytes())==analysis_record['sha256'],'main_eval_parent_analysis_file_changed')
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
        frames=checker.audit_frames(folder,records,study['index'],corpus,document('calibration.json'),imported,lock['identity'],
            study['evaluation_threshold'],codec,canonical,legacy_label_correction=False)
        h.need(study['actual_source_presentations']==study['complete_sample_windows']==frames['actual_windows'] and
            study['calibration_presentations']==frames['actual_windows']-266<=51 and lock['threshold']==study['evaluation_threshold'],
            'main_eval_actual_window_count_or_threshold')
        accepted=checker.audit_acceptance(study,lock,binding['training_complete'],frames['calibration'])
        archive_checks=[];case={'source_isi_s':corpus['target']['isi_s']}
        for archive,physical in [(learned,frames['initial_physical']),(evaluated,frames['first_test_physical'])]:
            graph={'final_identity':physical['identity'],'final_tree':physical['tree_model_identity'],'final_receiver':physical['receiver_model_identity']}
            archive_checks.append(graphs.audit_archive(archive,training_raw,graph,case,canonical))
        # Do not publish success until the final input-integrity check passes.
        for resolved,is_native in [(native,True),(parent,True),(analysis,False)]:
            h.verified_pointer(data,resolved['pointer_path'],seal,is_native)
        result.update(analysis_complete=True,native_execution_verified=True,classification_evaluated=True,case_id=case_id,
            native_manifest_sha256=native['pointer']['manifest']['sha256'],parent_native_manifest_sha256=parent['pointer']['manifest']['sha256'],
            parent_analysis_manifest_sha256=analysis['pointer']['manifest']['sha256'],source_input_fingerprint_sha256=condition['input_fingerprint_sha256'],
            source_training_complete=binding['training_complete'],source_training_state=binding['training_state'],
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
