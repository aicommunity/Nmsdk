"""Independently audit one actual P6 outcome and its complete five-span P5 lineage."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
import all_span_local_evaluation as e
import main_evaluation_lineage as h

def producer_dependencies(source,seal):
    root=Path(__file__).resolve().parents[3];paths=set()
    for module in list(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if name:
            path=Path(name).resolve()
            if path.is_relative_to(root):paths.add(path)
    records=[]
    for path in sorted(paths):
        name=path.relative_to(root).as_posix();raw=path.read_bytes().replace(b'\r\n',b'\n')
        h.need(path.suffix=='.py' and h.member(source,name).read_bytes().replace(b'\r\n',b'\n')==raw,
            'local_eval_loaded_reader_dependency_changed:'+name)
        records.append({'workspace_path':name,'canonical_lf_sha256':h.sha(raw)})
    h.need(records and Path(seal.__file__).read_bytes().replace(b'\r\n',b'\n')==
        (source/(h.SCRIPTS+'Seal-Server15Attempt.py')).read_bytes().replace(b'\r\n',b'\n'),'local_eval_reader_archive_adapter_changed')
    return records


def analyze(data,path,seal,output):
    h.need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','local_eval_reader_server15')
    data,_,_=seal.root_identity(data,h.ARCHIVE);output=output.resolve()
    h.need(output.is_relative_to(data/'Experiments') and not output.exists(),'local_eval_fresh_analysis_required');output.mkdir()
    result={'kind':'axone_all_spans_local_m4_evaluation_analysis','schema_version':1,'analysis_complete':False,
        'model_executed':False,'native_execution_verified':False,'classification_evaluated':False,'scientific_verdict':None,
        'producer_sha256':h.sha(Path(__file__).read_bytes())}
    try:
        native=e.evaluation_case(data,path,seal);source,declared=h.checked_source(native);case_id=native['case_id']
        producer_dependencies(source,seal)
        for name in ('Analyze-Server15AllSpanLocalEvaluation.py','all_span_local_evaluation.py','main_evaluation_audit.py',
                     'main_training_audit.py','Analyze-Server15CanonicalStudy.py','main_evaluation_lineage.py'):
            h.need(h.SCRIPTS+name in declared,'local_eval_reader_not_declared:'+name)
        for name in ('Analyze-Server15AllSpanLocalEvaluation.py','all_span_local_evaluation.py'):
            h.need(Path(__file__).with_name(name).read_bytes().replace(b'\r\n',b'\n')==
                (source/(h.SCRIPTS+name)).read_bytes().replace(b'\r\n',b'\n'),'local_eval_reader_differs_from_declared_source')
        index=h.read(source/(e.RUNTIME+'conditions.json'));config=h.source_document(source,declared,index['configurations'][case_id])
        checked=e.runtime_configuration(source,config,declared);corpus=checked['corpus'];inputs=checked['inputs']
        source_commit=h.read(native['gate']/'runtime.json')['source_closure']['root']['head']
        e.bound_admission(source,source,source_commit,data,config['declaration_admission'],seal)
        parent=e.parent(data,h.member(data,inputs['native_pointer_relative']),h.member(data,inputs['analysis_pointer_relative']),
                        h.member(data,inputs['cold_analysis_pointer']['archive_relative']),seal)
        h.need(parent['span']==config['span_ms'] and inputs['native_pointer_sha256']==e.record(parent['native']['pointer_path'])['sha256'] and
            inputs['analysis_pointer_sha256']==e.record(parent['analysis_path'])['sha256'] and
            inputs['native_manifest_sha256']==parent['native']['pointer']['manifest']['sha256'] and
            inputs['analysis_manifest_sha256']==parent['analysis_pointer']['manifest']['sha256'] and
            e.pointer_record(data,parent['cold_path'],parent['cold_pointer'])==inputs['cold_analysis_pointer'],'local_eval_bound_parent_changed')
        rows=[row for row in inputs['cases'] if row['id']==case_id];h.need(len(rows)==1,'local_eval_bound_condition_missing');binding=rows[0]
        codec=h.load('all_span_eval_reader_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        actual=e.training_entry(data,parent,case_id,codec)
        h.need(actual['entry']==binding and actual['condition_raw']==h.member(source,config['training_condition_record']['workspace_path']).read_bytes() and
               h.sha(actual['condition_raw'])==config['training_condition_sha256'],'local_eval_bound_primary_parent_changed')
        folder=native['gate']/'native-gate/native/AxoneAllSpansLocalM4Evaluation'/case_id;study=h.read(folder/'study.json')
        artifacts={r['path']:r for r in study['artifacts']}
        h.need(len(artifacts)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*artifacts},'local_eval_output_inventory')
        for r in artifacts.values():codec.payload(folder,r)
        def raw(name):
            keys=[k for k in (name,name+'.zlib') if k in artifacts];h.need(len(keys)==1,'local_eval_missing_payload:'+name)
            return codec.payload(folder,artifacts[keys[0]])
        def document(name):return json.loads(raw(name))
        h.need(document('condition.json')==config and document('training-inputs.json')==inputs and document('corpus.json')==corpus and
            raw('source-archive.json')==actual['archive_raw'] and raw('source-training.json')==actual['report_raw'],'local_eval_executed_input_changed')
        h.need(study['kind']=='axone_all_spans_local_m4_evaluation_observation' and study['id']==case_id and study['span_ms']==config['span_ms'] and
            study['complete'] is True and study['classification_evaluated'] is True and study['training_attestation_transferred'] is False and
            study['parent_native_manifest_sha256']==inputs['native_manifest_sha256'] and
            study['parent_analysis_manifest_sha256']==inputs['analysis_manifest_sha256'] and
            study['source_training_state']==binding['training_state'] and study['independent_test_windows']==257 and
            study['historical_windows']==8 and study['cold_target_replay_all_samples_equal'] is True,'local_eval_native_study_scope')
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        checker=h.load('all_span_eval_reader_frames',source/(h.SCRIPTS+'main_evaluation_audit.py'))
        graphs=h.load('all_span_eval_reader_graphs',source/(h.SCRIPTS+'main_training_audit.py'))
        learned=json.loads(actual['archive_raw']);imported=document('imported-identity.json');lock=document('pre-test-lock.json');evaluated=document('evaluation-archive.json')
        h.need(imported==learned['physical_identity'] and lock['identity']==evaluated['physical_identity'] and
            lock['parent_native_manifest_sha256']==inputs['native_manifest_sha256'] and
            lock['parent_analysis_manifest_sha256']==inputs['analysis_manifest_sha256'],'local_eval_import_or_pretest_lock_changed')
        frames=checker.audit_frames(folder,artifacts,study['index'],corpus,document('calibration.json'),imported,lock['identity'],
                                  study['evaluation_threshold'],codec,canonical,legacy_label_correction=False)
        h.need(study['actual_source_presentations']==study['complete_sample_windows']==frames['actual_windows'] and
            study['calibration_presentations']==frames['actual_windows']-266<=51 and lock['threshold']==study['evaluation_threshold'],
            'local_eval_actual_window_count_or_threshold')
        accepted=checker.audit_acceptance(study,lock,binding['training_complete'],frames['calibration'])
        archives=[]
        for archive,physical in ((learned,frames['initial_physical']),(evaluated,frames['first_test_physical'])):
            graph={'final_identity':physical['identity'],'final_tree':physical['tree_model_identity'],'final_receiver':physical['receiver_model_identity']}
            archives.append(graphs.audit_archive(archive,actual['report_raw'],graph,{'source_isi_s':corpus['target']['isi_s']},canonical))
        for pp,is_native in ((native['pointer_path'],True),(parent['native']['pointer_path'],True),(parent['analysis_path'],False),(parent['cold_path'],False)):
            h.verified_pointer(data,pp,seal,is_native)
        dependencies=producer_dependencies(source,seal)
        result.update(analysis_complete=True,native_execution_verified=True,classification_evaluated=True,case_id=case_id,span_ms=config['span_ms'],
            method=config['method'],role=config['role'],plasticity_enabled=config['plasticity_enabled'],
            training_state=binding['training_state'],training_complete=binding['training_complete'],classifier_accepted_before_test=accepted,
            diagnostic_evaluation=not accepted,native_manifest_sha256=native['pointer']['manifest']['sha256'],
            parent_native_manifest_sha256=inputs['native_manifest_sha256'],parent_analysis_manifest_sha256=inputs['analysis_manifest_sha256'],
            source_corpus_sha256=config['corpus_sha256'],actual_evaluation_windows=frames['actual_windows'],actual_samples=frames['actual_samples'],
            calibration=frames['calibration'],independent_counts=frames['independent_counts'],historical_counts=frames['historical_counts'],
            terminal_packet_extra_test_windows=frames['terminal_packet_extra_test_windows'],terminal_packet_loss_test_windows=frames['terminal_packet_loss_test_windows'],
            cold_target_replay_all_samples_equal=True,label_corrections=frames['label_corrections'],archive_checks=archives,
            native_pointer_relative=Path(path).resolve().relative_to(data).as_posix(),source_commit=source_commit,
            training_source_configuration_record=config['training_source_configuration_record'],
            declaration_admission_manifest_sha256=config['declaration_admission']['manifest_sha256'],reader_dependencies=dependencies)
    except Exception as error:result.update(analysis_complete=False,native_execution_verified=False,classification_evaluated=False,
        error=str(error),traceback=traceback.format_exc())
    (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','case_id','actual_evaluation_windows','error')}))
    return 0 if result['analysis_complete'] else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--archive-adapter-sha256',required=True);a=p.parse_args();sys.dont_write_bytecode=True
    h.need(e.record(a.archive_adapter)['sha256']==a.archive_adapter_sha256,'local_eval_reader_archive_adapter_changed')
    seal=h.load('all_span_eval_reader_archive',a.archive_adapter)
    return analyze(a.data_root,a.gate_pointer,seal,a.output)

if __name__=='__main__':raise SystemExit(main())
