"""Join accepted P5 journal decompositions; revalidate actual parents and report hashes."""
from __future__ import annotations
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import all_span_local_evaluation as e
from Scripts.StructTrain.AxoneTimeLearner.main_group_admission import _git,GIT

h=e.h;ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner');KIND='axone_local_feedback_mechanism_analysis'
ALGORITHM=h.SCRIPTS+'local_feedback_mechanism.py'
LEGACY_ROOT='75c470c8f';LEGACY_FULL='75c470c8f87bf152a30bed9bf9ed25caaeb34217'

def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v

def wanted():
    return {f'span{s}_{state}_{mode}' for s in e.SPANS for state in ('uniform','hetero') for mode in
        ('teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')}

def combine(reports):
    h.need(type(reports) is list and len(reports)==3,'mechanism_join_three_reports')
    rows=[]
    for report in reports:
        h.need(report.get('kind')==KIND and report.get('analysis_complete') is True and
            report.get('models_executed') is False and report.get('raw_waveforms_reaudited') is False and
            report.get('classification_evaluated') is False and report.get('threshold_bootstrap_cause_isolated') is False,
            'mechanism_join_accepted_journal_scope')
        rows.extend(deepcopy(report['conditions']))
    h.need(len(rows)==40 and {r['id'] for r in rows}==wanted(),'mechanism_join_all_forty_unique_outcomes')
    for row in rows:
        span=row['span_ms'];h.need(type(span) is int and span in e.SPANS and row['id'].startswith('span'+str(span)+'_') and
            row['learning_presentations']==120 and type(row['learning_presentations']) is int and len(row['paths'])==4 and
            row['new_model_executed'] is False and row['classification_evaluated'] is False,
            'mechanism_join_condition_scope')
        h.need(row['final_ticks'][3]==row['initial_ticks'][3] and
            (row['plasticity_enabled'] or row['final_ticks']==row['initial_ticks']),'mechanism_join_reference_or_frozen_changed')
        if row['no_learning_feedback_edges']:
            h.need(all(p['feedback_edges']==0 and p['sum_event_updates_s']==0. for p in row['paths']) and
                row['all_event_updates_zero'] is True and row['actual_delay_change_windows']==0 and
                row['final_ticks']==row['initial_ticks'],'mechanism_join_zero_feedback_invariant')
    by_span={}
    for span in e.SPANS:
        selected=[r for r in rows if r['span_ms']==span]
        h.need(len(selected)==8,'mechanism_join_all_eight_per_duration')
        by_span[str(span)]=dict(conditions=8,learning_windows=sum(r['learning_presentations'] for r in selected),
            activity_conditions=sum(r['method']=='receiver_activity' for r in selected),
            teacher_conditions=sum(r['method']=='physical_teacher' for r in selected),
            delivered_feedback_edges=sum(p['feedback_edges'] for r in selected for p in r['paths']),
            actual_delay_change_windows=sum(r['actual_delay_change_windows'] for r in selected),
            clipped_path_occurrences=sum(r['clipped_path_occurrences'] for r in selected))
    activity=[r for r in rows if r['method']=='receiver_activity']
    return dict(conditions=sorted(rows,key=lambda r:(r['span_ms'],r['id'])),condition_count=40,
        learning_windows=sum(r['learning_presentations'] for r in rows),by_span=by_span,
        activity_summary=dict(conditions=len(activity),learning_windows=sum(r['learning_presentations'] for r in activity),
            delivered_feedback_edges=sum(p['feedback_edges'] for r in activity for p in r['paths']),
            actual_delay_change_windows=sum(r['actual_delay_change_windows'] for r in activity),
            all_event_updates_zero=all(r['all_event_updates_zero'] for r in activity)),inferential_pooling_performed=False)

def config_valid(config):
    h.need(config.get('kind')=='axone_local_feedback_mechanism_aggregation_configuration' and
        config.get('schema_version')==1 and type(config['schema_version']) is int and
        config.get('new_model_execution_allowed') is False and config.get('raw_waveforms_reaudited') is False and
        config.get('threshold_cause_isolated') is False and config.get('classification_evaluated') is False and
        len(config.get('reports',[]))==3,'mechanism_join_configuration')
    for row in config['reports']:
        for key in ('pointer','report'):
            name=row[key];h.need(type(name) is str and '\\' not in name and ':' not in name and '..' not in Path(name).parts and
                name.startswith('Seals/' if key=='pointer' else 'Experiments/'),'mechanism_join_source_path')
        h.need(re.fullmatch('[0-9a-f]{64}',row['expected_manifest_sha256']),'mechanism_join_source_manifest')

def run(a):
    h.need(socket.gethostname().upper()=='AQUA3060','server15_only')
    source=a.source_root.resolve(strict=True);manifest=h.read(a.source_manifest)
    driver=load_module('feedback_aggregation_source_inventory',source/(h.SCRIPTS+'Analyze-Server15LocalFeedbackMechanism.py'))
    driver.source_inventory(source,manifest);config=h.read(h.member(source,a.configuration));config_valid(config)
    seal=h.load('feedback_join_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'));data,_,_=seal.root_identity(a.data_root,h.ARCHIVE)
    out=a.output.resolve();h.need(out.is_relative_to(data/'Experiments') and not out.exists(),'mechanism_join_fresh_output');out.mkdir()
    result=dict(kind=KIND,schema_version=1,analysis_complete=False,scope='verified aggregation of prior event/edit decompositions; no new model or event replay',
        root_commit=manifest['root_commit'],producer_sha256=h.sha(Path(__file__).read_bytes()),
        models_executed=False,raw_waveforms_reaudited=False,classification_evaluated=False,threshold_bootstrap_cause_isolated=False)
    try:
        reports=[];provenance=[];parents={};math_sha=h.sha((source/ALGORITHM).read_bytes())
        for ref in config['reports']:
            path=h.member(data,ref['pointer']);pointer=h.verified_pointer(data,path,seal,False)
            h.need(pointer['manifest']['sha256']==ref['expected_manifest_sha256'],'mechanism_join_bound_archive_changed')
            folder=h.member(data,pointer['attempt_relative']);report_path=h.member(data,ref['report'])
            h.need(report_path.is_relative_to(folder),'mechanism_join_report_outside_bound_archive')
            report=h.read(report_path);root=report['root_commit']
            h.need(type(root) is str and (re.fullmatch('[0-9a-f]{40}',root) or root==LEGACY_ROOT),'mechanism_join_source_commit')
            full=_git(ROOT,'rev-parse',root+'^{commit}');h.need(root!=LEGACY_ROOT or full==LEGACY_FULL,'mechanism_join_legacy_commit_disagrees')
            _git(ROOT,'merge-base','--is-ancestor',full,manifest['root_commit'])
            old=subprocess.check_output([GIT,'-C',str(ROOT),'show',full+':'+ALGORITHM],creationflags=0x08000000)
            h.need(h.sha(old)==math_sha,'mechanism_join_rule_decomposition_algorithm_changed')
            reports.append(report);provenance.append(dict(pointer=e.pointer_record(data,path,pointer),report_record=dict(path=str(report_path),**e.record(report_path)),
                original_root_commit=root,resolved_full_root_commit=full,decomposition_source_sha256=math_sha))
            for entry in report['parents']:
                span=entry['span_ms'];h.need(span not in parents,'mechanism_join_duplicate_duration_parent')
                cold=config['cold_analysis_pointer']
                parents[span]=e.parent(data,h.member(data,entry['native']['archive_relative']),h.member(data,entry['analysis']['archive_relative']),
                    h.member(data,cold),seal)
                parent=parents[span]
                h.need(parent['span']==span and e.pointer_record(data,parent['native']['pointer_path'],parent['native']['pointer'])==entry['native'] and
                    e.pointer_record(data,parent['analysis_path'],parent['analysis_pointer'])==entry['analysis'],
                    'mechanism_join_parent_pointer_binding_changed')
        joined=combine(reports);h.need(set(parents)==set(e.SPANS),'mechanism_join_all_five_real_parents')
        codec=h.load('mechanism_join_training_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        for row in joined['conditions']:
            parent=parents[row['span_ms']];actual=e.training_entry(data,parent,row['id'],codec)
            checked=next(r for r in parent['analysis']['conditions'] if r['id']==row['id'])
            h.need(row['training_report_sha256']==h.sha(actual['report_raw']) and row['method']==actual['condition']['method'] and
                row['plasticity_enabled'] is actual['condition']['plasticity_enabled'] and row['initial_ticks']==checked['initial_ticks'] and
                row['final_ticks']==checked['final_ticks'] and row['state']==checked['state'],'mechanism_join_real_training_report_or_readback_changed')
            archive=actual['entry']['archive']['raw_sha256']
            h.need('trained_archive_raw_sha256' not in row or row['trained_archive_raw_sha256']==archive,'mechanism_join_trained_archive_changed')
            row['trained_archive_raw_sha256']=archive
        for ref in config['reports']:h.verified_pointer(data,h.member(data,ref['pointer']),seal,False)
        driver.source_inventory(source,manifest)
        result.update(joined,analysis_complete=True,spans_ms=list(e.SPANS),report_provenance=provenance,
            configuration=dict(workspace_path=a.configuration,sha256=h.sha(h.member(source,a.configuration).read_bytes())),
            decomposition_source_sha256=math_sha,all_forty_training_report_hashes_reverified=True,
            individual_event_decompositions_recomputed_in_this_join=False)
    except Exception:result['error']=traceback.format_exc()
    (out/'result.json').write_bytes(e.encoded(result));print(json.dumps({k:result.get(k) for k in ('analysis_complete','condition_count','learning_windows','error')}))
    return 0 if result['analysis_complete'] else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-root','source-manifest','data-root','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--configuration',required=True);return run(p.parse_args())
if __name__=='__main__':raise SystemExit(main())
