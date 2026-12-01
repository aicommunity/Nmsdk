"""Decompose actual P5 local event/edit journals using their registered audits."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import socket
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parents[3]));sys.path.insert(0,str(Path(__file__).resolve().parent))
import all_span_local_evaluation as e
import local_feedback_mechanism as mechanism

h=e.h;KIND='axone_local_feedback_mechanism_analysis'


def config_valid(value):
    h.need(value.get('kind')=='axone_local_feedback_mechanism_configuration' and
        type(value.get('schema_version')) is int and value['schema_version']==1 and
        value.get('new_model_execution_allowed') is False and value.get('classification_evaluated') is False and
        value.get('raw_waveforms_reaudited') is False and value.get('threshold_cause_isolated') is False,
        'mechanism_configuration_scope')
    span=value.get('span_ms');h.need(type(span) is int and span in e.SPANS,'mechanism_configuration_duration')
    wanted={f'span{span}_{state}_{mode}' for state in ('uniform','hetero') for mode in
        ('teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')}
    h.need(type(value.get('condition_ids')) is list and len(value['condition_ids'])==8 and
        set(value['condition_ids'])==wanted,'mechanism_all_eight_local_conditions')
    for key in ('training_native_pointer','training_analysis_pointer','cold_analysis_pointer'):
        name=value.get(key);h.need(type(name) is str and name.startswith('Seals/') and name.endswith('/pointer.archive.json') and
            '\\' not in name and ':' not in name and '..' not in Path(name).parts,'mechanism_parent_pointer_member')
    return wanted


def source_inventory(source,manifest):
    h.need(manifest.get('kind')=='axone_local_feedback_mechanism_source_inventory' and
        type(manifest.get('root_commit')) is str and re.fullmatch('[0-9a-f]{40}',manifest['root_commit']) and
        type(manifest.get('source_records')) is dict and manifest['source_records'] and
        {p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}==set(manifest['source_records']),
        'mechanism_source_inventory')
    for name,value in manifest['source_records'].items():
        raw=h.member(source,name).read_bytes()
        h.need({'bytes':len(raw),'sha256':h.sha(raw)}==value,'mechanism_source_changed:'+name)


def run(a):
    h.need(socket.gethostname().upper()=='AQUA3060','server15_only')
    source=a.source_root.resolve(strict=True);manifest=h.read(a.source_manifest);source_inventory(source,manifest)
    config_path=h.member(source,a.configuration);config=h.read(config_path);wanted=config_valid(config)
    seal=h.load('feedback_mechanism_archive',source/(h.SCRIPTS+'Seal-Server15Attempt.py'))
    data,_,_=seal.root_identity(a.data_root,h.ARCHIVE);output=a.output.resolve()
    h.need(output.is_relative_to(data/'Experiments') and not output.exists(),'mechanism_fresh_owned_output')
    output.mkdir()
    result={'kind':KIND,'schema_version':1,'analysis_complete':False,'root_commit':manifest['root_commit'],
        'producer_sha256':h.sha(Path(__file__).read_bytes()),'source_manifest_sha256':h.sha(a.source_manifest.read_bytes()),
        'configuration':{'workspace_path':a.configuration,'sha256':h.sha(config_path.read_bytes())},
        'spans_ms':[config['span_ms']],'conditions':[],'parents':[],
        'models_executed':False,'raw_waveforms_reaudited':False,'classification_evaluated':False,'threshold_bootstrap_cause_isolated':False}
    try:
        parent=e.parent(data,h.member(data,config['training_native_pointer']),h.member(data,config['training_analysis_pointer']),
            h.member(data,config['cold_analysis_pointer']),seal)
        h.need(parent['span']==config['span_ms'],'mechanism_parent_duration')
        codec=h.load('feedback_mechanism_codec',source/(h.SCRIPTS+'Analyze-Server15CanonicalStudy.py'))
        checked={r['id']:r for r in parent['analysis']['conditions']};curves={}
        for selected in config['condition_ids']:
            actual=e.training_entry(data,parent,selected,codec);case=actual['condition'];report=json.loads(actual['report_raw'])
            h.need(case['id']==selected and case['span_ms']==config['span_ms'] and
                all({key:rule[key] for key in case['rule']}==case['rule'] for rule in report['rules']),
                'mechanism_actual_rule_or_condition_changed')
            row,curve=mechanism.analyze_report(report,case,checked[selected]['initial_ticks'],checked[selected]['final_ticks'])
            row['training_report_sha256']=h.sha(actual['report_raw']);row['trained_archive_raw_sha256']=actual['entry']['archive']['raw_sha256']
            result['conditions'].append(row);curves[selected]=curve
        h.need({r['id'] for r in result['conditions']}==wanted and len(result['conditions'])==8,'mechanism_complete_local_inventory')
        result['parents']=[{'span_ms':parent['span'],
            'native':e.pointer_record(data,parent['native']['pointer_path'],parent['native']['pointer']),
            'analysis':e.pointer_record(data,parent['analysis_path'],parent['analysis_pointer']),
            'cold_analysis':e.pointer_record(data,parent['cold_path'],parent['cold_pointer']),
            'registered_raw_reader':parent['reader_provenance']}]
        (output/'delay-curves.json').write_bytes(e.encoded(curves))
        result['learning_windows']=sum(r['learning_presentations'] for r in result['conditions'])
        source_inventory(source,manifest);result['analysis_complete']=True
    except Exception:result['error']=traceback.format_exc()
    (output/'result.json').write_bytes(e.encoded(result))
    print(json.dumps({key:result.get(key) for key in ('analysis_complete','learning_windows','error')}))
    return 0 if result['analysis_complete'] else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','source-manifest','data-root','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--configuration',required=True);a=p.parse_args();return run(a)
if __name__=='__main__':raise SystemExit(main())
