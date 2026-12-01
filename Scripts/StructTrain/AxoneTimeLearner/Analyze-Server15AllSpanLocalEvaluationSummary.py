"""Join fifty real independently audited P6 outcomes without selecting winners."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import socket
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
import all_span_local_evaluation as e
import main_evaluation_lineage as h

def values(configurations,rows):
    """Pure aggregation; provenance verification is mandatory in the caller."""
    h.need(len(configurations)==50 and len(rows)==len({r['case_id'] for r in rows})==50 and
        {r['case_id'] for r in rows}==set(configurations),'local_eval_summary_all_fifty_required')
    h.need(Counter(c['span_ms'] for c in configurations.values())==Counter({s:10 for s in e.SPANS}),'local_eval_summary_duration_coverage')
    clean=[]
    for row in rows:
        config=configurations[row['case_id']]
        h.need(row['span_ms']==config['span_ms'] and row['method']==config['method'] and row['role']==config['role'] and
            row['plasticity_enabled'] is config['plasticity_enabled'] and row['source_corpus_sha256']==config['corpus_sha256'],
            'local_eval_summary_factors_or_corpus_changed')
        h.need(type(row['training_complete']) is bool and type(row['calibration']['confirmed']) is bool and
            type(row['classifier_accepted_before_test']) is bool and
            row['classifier_accepted_before_test'] is (row['training_complete'] and row['calibration']['confirmed']) and
            row['diagnostic_evaluation'] is (not row['classifier_accepted_before_test']) and
            row['cold_target_replay_all_samples_equal'] is True and row['label_corrections']==[],
            'local_eval_summary_false_acceptance_or_correction')
        h.need(type(row['actual_evaluation_windows']) is int and row['actual_evaluation_windows'] in (283,300,317) and
            row['actual_samples']==row['actual_evaluation_windows']*30001,'local_eval_summary_window_inventory')
        for field in ('independent_counts','historical_counts'):
            counts=row[field]
            h.need(all(type(counts[k]) is int and counts[k]>=0 for k in ('TP','FP','FN','TN','target_trials_with_outside_spikes')),
                   'local_eval_summary_invalid_counts')
            h.need(sum(counts[k] for k in ('TP','FP','FN','TN'))==(257 if field=='independent_counts' else 8),
                   'local_eval_summary_confusion_inventory')
        c=row['independent_counts'];h.need(c['TP']+c['FN']==1 and c['FP']+c['TN']==256,'local_eval_summary_test_roles')
        clean.append({k:row[k] for k in ('case_id','span_ms','method','role','plasticity_enabled','training_state','training_complete',
            'classifier_accepted_before_test','diagnostic_evaluation','calibration','independent_counts','historical_counts',
            'actual_evaluation_windows','actual_samples','terminal_packet_extra_test_windows','terminal_packet_loss_test_windows',
            'cold_target_replay_all_samples_equal','parent_native_manifest_sha256','parent_analysis_manifest_sha256')})
        clean[-1]['initial_state_id']=row['case_id'].split('_')[1]
    by_span={}
    for span in e.SPANS:
        selected=[r for r in clean if r['span_ms']==span]
        h.need(len({r['parent_native_manifest_sha256'] for r in selected})==1 and
               len({r['parent_analysis_manifest_sha256'] for r in selected})==1,'local_eval_summary_mixed_training_batch')
        by_span[str(span)]={'conditions':10,'training_complete':sum(r['training_complete'] for r in selected),
            'calibration_confirmed':sum(r['calibration']['confirmed'] for r in selected),
            'classifiers_accepted':sum(r['classifier_accepted_before_test'] for r in selected),
            'diagnostic_outcomes':sum(r['diagnostic_evaluation'] for r in selected),
            'actual_windows':sum(r['actual_evaluation_windows'] for r in selected)}
    h.need(len({r['parent_native_manifest_sha256'] for r in clean})==5,'local_eval_summary_five_training_batches_required')
    return {'conditions':sorted(clean,key=lambda r:r['case_id']),'by_span_ms':by_span,'condition_count':50,
        'classifiers_accepted':sum(r['classifier_accepted_before_test'] for r in clean),
        'diagnostic_outcomes':sum(r['diagnostic_evaluation'] for r in clean),
        'actual_windows':sum(r['actual_evaluation_windows'] for r in clean),
        'actual_samples':sum(r['actual_samples'] for r in clean),'failed_training_outcomes_retained':True,
        'shared_Test_rows_are_not_independent_training_replicates':True,'inferential_pooling_performed':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','archive-adapter','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--analysis-pointers',type=Path,nargs=50,required=True);p.add_argument('--archive-adapter-sha256',required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    h.need(socket.gethostname().upper()=='AQUA3060' and e.record(a.archive_adapter)['sha256']==a.archive_adapter_sha256,'local_eval_summary_server_and_adapter')
    seal=h.load('all_span_eval_summary_archive',a.archive_adapter);data,_,_=seal.root_identity(a.data_root,h.ARCHIVE)
    out=a.output.resolve();h.need(out.is_relative_to(data/'Experiments') and not out.exists(),'local_eval_summary_fresh_output_required');out.mkdir()
    result={'kind':'axone_all_spans_local_m4_evaluation_summary','schema_version':1,'analysis_complete':False,
        'model_executed':False,'scientific_verdict':None,'producer_sha256':e.record(Path(__file__))['sha256']}
    try:
        rows=[];parents=[];sources=set();manifests=set();configurations=None;final_checks={};first_native=None
        for path in a.analysis_pointers:
            pointer=h.verified_pointer(data,path,seal,False);folder=h.member(data,pointer['attempt_relative']);row=h.read(folder/'result.json')
            h.need(row['kind']=='axone_all_spans_local_m4_evaluation_analysis' and row['analysis_complete'] is True and
                row['native_execution_verified'] is True and row['classification_evaluated'] is True,'local_eval_summary_requires_actual_completed_analysis')
            native_path=h.member(data,row['native_pointer_relative']);native=e.evaluation_case(data,native_path,seal)
            if first_native is None:first_native=native
            final_checks[native_path]=True
            source,declared=h.checked_source(native);source_name=str(source);sources.add(source_name)
            h.need(row['case_id']==native['case_id'] and row['native_manifest_sha256']==native['pointer']['manifest']['sha256'] and
                row['producer_sha256']==e.record(source/(h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluation.py'))['sha256'] and
                row['source_commit']==h.read(native['gate']/'runtime.json')['source_closure']['root']['head'],
                'local_eval_summary_analysis_not_bound_to_native')
            h.need(row['native_manifest_sha256'] not in manifests,'local_eval_summary_duplicate_native');manifests.add(row['native_manifest_sha256'])
            index_name=e.RUNTIME+'conditions.json';h.need(index_name in declared,'local_eval_summary_selector_not_declared')
            index=h.read(source/index_name)
            if configurations is None:
                configurations={key:h.source_document(source,declared,value) for key,value in index['configurations'].items()}
            config=configurations[row['case_id']];checked=e.runtime_configuration(source,config,declared);inputs=checked['inputs']
            parent=e.parent(data,h.member(data,inputs['native_pointer_relative']),h.member(data,inputs['analysis_pointer_relative']),
                            h.member(data,inputs['cold_analysis_pointer']['archive_relative']),seal)
            final_checks[parent['native']['pointer_path']]=True;final_checks[parent['analysis_path']]=False;final_checks[parent['cold_path']]=False
            final_checks[h.member(data,config['declaration_admission']['archive_relative'])]=True
            e.bound_admission(source,source,row['source_commit'],data,config['declaration_admission'],seal)
            h.need(row['parent_native_manifest_sha256']==parent['native']['pointer']['manifest']['sha256'] and
                row['parent_analysis_manifest_sha256']==parent['analysis_pointer']['manifest']['sha256'],
                'local_eval_summary_parent_lineage_changed')
            rows.append(row);parents.append({'case_id':row['case_id'],'analysis_pointer':Path(path).resolve().relative_to(data).as_posix(),
                'analysis_pointer_sha256':e.record(path)['sha256'],'native_pointer':native_path.relative_to(data).as_posix(),
                'native_manifest_sha256':row['native_manifest_sha256']})
        h.need(len(sources)==1,'local_eval_summary_mixed_runtime_sources')
        joined=values(configurations,rows)
        for path,native_role in final_checks.items():h.verified_pointer(data,path,seal,native_role)
        for path in a.analysis_pointers:h.verified_pointer(data,path,seal,False)
        h.checked_source(first_native)
        reader=h.load('local_eval_summary_dependencies',source/(h.SCRIPTS+'Analyze-Server15AllSpanLocalEvaluation.py'))
        dependencies=reader.producer_dependencies(source,seal)
        result.update(joined,analysis_complete=True,verified_native_cases=50,windows_source_root=next(iter(sources)),parents=parents,
            reader_dependencies=dependencies)
    except Exception as error:result.update(analysis_complete=False,error=str(error),traceback=traceback.format_exc())
    (out/'result.json').write_bytes(e.encoded(result));print(json.dumps({k:result.get(k) for k in ('analysis_complete','condition_count','actual_windows','error')}))
    return 0 if result['analysis_complete'] else 1

if __name__=='__main__':raise SystemExit(main())
