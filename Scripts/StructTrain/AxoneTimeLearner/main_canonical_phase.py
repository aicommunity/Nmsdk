"""Require all sixty audited canonical outcomes before heterogeneous main AX runs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_evaluation_lineage as h

NAME=h.SCRIPTS+'main_canonical_phase.py'
INDEX=h.BASE+'P4/main-axone-training-index.json'
KIND='axone_main_canonical_phase_analysis'


def canonical_ids():
    return {f'axone_span{s}_c{c}pf_{n}_canonical_b{b}' for s in (25,50,100,200,480)
        for c in (25,1000) for n in ('ns','rs') for b in (128,512,2048)}


def all_ids():
    return canonical_ids()|{f'axone_span{s}_c{c}pf_{n}_hetero_s0{k}_b2048' for s in (25,50,100,200,480)
        for c in (25,1000) for n in ('ns','rs') for k in range(10)}


def file_record(path):
    raw=Path(path).read_bytes();return {'bytes':len(raw),'sha256':h.sha(raw)}


def lf_record(path):
    raw=Path(path).read_bytes().replace(b'\r\n',b'\n');return {'canonical_lf_bytes':len(raw),'canonical_lf_sha256':h.sha(raw)}


def checked_index(source):
    index=h.read(source/INDEX)
    h.need(index.get('kind')=='axone_main_training_index' and index.get('runtime_execution_allowed') is True and
        index.get('protocol_id')=='P4-main-axone-training-v3' and set(index['configurations'])==all_ids(),
        'main_phase_bound_two_hundred_sixty_index_required')
    return index


def checked_configuration(source,index,case_id):
    h.need(case_id in index['configurations'],'main_phase_unknown_case')
    record=index['configurations'][case_id];path=h.member(source,record['workspace_path'])
    h.need(lf_record(path)=={k:record[k] for k in ('canonical_lf_bytes','canonical_lf_sha256')},'main_phase_changed_configuration')
    config=h.read(path);record=config['source_condition_record'];path=h.member(source,record['workspace_path'])
    h.need(lf_record(path)=={k:record[k] for k in ('canonical_lf_bytes','canonical_lf_sha256')},'main_phase_changed_input_condition')
    condition=h.read(path)
    h.need(config['id']==condition['id']==case_id and condition['method']=='axone','main_phase_wrong_condition')
    canonical=case_id in canonical_ids()
    h.need((condition['initial_state']['seed_index'] is None)==canonical,'main_phase_initial_state_does_not_match_case')
    state=condition['initial_state'];seed=state['seed_index']
    h.need((canonical and state['kind']=='canonical') or (type(seed) is int and 0<=seed<=9 and
        state['kind']==f'hetero_s0{seed}' and f'_hetero_s0{seed}_b2048' in case_id),'main_phase_wrong_seed_identity')
    return config,condition


def summary(rows):
    h.need(len(rows)==60 and {r['case_id'] for r in rows}==canonical_ids(),'main_phase_all_sixty_unique_canonical_outcomes_required')
    recovered=[r for r in rows if r.get('provenance_kind')=='physical_reconstruction_v1']
    if recovered:
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_training import validate_rows
        validate_rows(recovered)
    ordinary=[r for r in rows if r not in recovered]
    h.need(all(r.get('provenance_kind','direct_training_v1')=='direct_training_v1' for r in ordinary),
        'main_phase_unknown_provenance')
    h.need(len({r['native_pointer']['sha256'] for r in ordinary})==len(ordinary) and
        len({r['analysis_pointer']['sha256'] for r in ordinary})==len(ordinary),'main_phase_reused_parent')
    if recovered:
        h.need(not {r['native_pointer']['sha256'] for r in recovered}&{r['native_pointer']['sha256'] for r in ordinary} and
            not {r['analysis_pointer']['sha256'] for r in recovered}&{r['analysis_pointer']['sha256'] for r in ordinary},
            'main_phase_reused_parent')
    h.need(all(type(r['training_complete']) is bool and type(r['presentations']) is int and
        0<r['presentations']<=int(r['case_id'].rsplit('_b',1)[1]) and
        r['state'] in ('Exact','OutsideTolerance','BudgetExhausted','InvalidObservation') and
        (r['state']=='Exact')==r['training_complete'] for r in rows),'main_phase_invalid_outcome')
    return {'condition_count':60,'training_exact':sum(r['training_complete'] for r in rows),
        'training_not_exact':sum(not r['training_complete'] for r in rows),
        'presentations':sum(r['presentations'] for r in rows),'success_required_to_proceed':False}


def pointer_record(data,path,pointer):
    return {'archive_relative':Path(path).resolve(strict=True).relative_to(data).as_posix(),
        **file_record(path),'manifest_sha256':pointer['manifest']['sha256']}


def collect(source,root_commit,data,analysis_paths,seal,output,recovery_analysis_pointer=None):
    h.need(socket.gethostname().upper()=='AQUA3060','main_phase_server15_required')
    h.need(not output.exists() and len(analysis_paths)==(50 if recovery_analysis_pointer is not None else 60),
        'main_phase_fresh_output_and_sixty_analyses_required')
    h.need(Path(__file__).read_bytes()==(source/NAME).read_bytes(),'main_phase_unregistered_producer')
    index=checked_index(source);rows=[]
    if recovery_analysis_pointer is not None:
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_training import collect as recover
        rows=recover(source,data,seal,recovery_analysis_pointer)
    for path in analysis_paths:
        pointer=h.verified_pointer(data,path,seal,False);folder=h.member(data,pointer['attempt_relative']);result=h.read(folder/'result.json')
        case_id=result.get('case_id');h.need(case_id in canonical_ids(),'main_phase_not_a_main_canonical_outcome')
        native_path=Path(result['input_native_pointer']).resolve(strict=True)
        native=h.native_case(data,native_path,seal,'training',case_id)
        checked=h.training_analysis(data,path,seal,native)
        runtime=h.read(native['gate']/'runtime.json')
        h.need(runtime['source_closure']['root']['head']==root_commit and
            lf_record(checked['source']/INDEX)==lf_record(source/INDEX),'main_phase_different_frozen_campaign')
        config,condition=checked_configuration(source,index,case_id)
        h.need(condition['initial_state']['seed_index'] is None and h.read(native['gate']/'main-condition.json')==config,
            'main_phase_borrowed_condition')
        proof=[Path(path).resolve(strict=True),native_path,folder/'result.json',native['gate']/'result.json',
            native['gate']/'runtime.json',native['gate']/'native-gate/native.xml']
        rows.append({'case_id':case_id,'native_pointer':pointer_record(data,native_path,native['pointer']),
            'analysis_pointer':pointer_record(data,path,pointer),'state':result['training']['state'],
            'training_complete':result['training']['exact'],'presentations':result['training']['presentations'],
            'proof_files':[{'archive_relative':p.relative_to(data).as_posix(),**file_record(p)} for p in proof]})
    result={'kind':KIND,'schema_version':2 if recovery_analysis_pointer is not None else 1,'analysis_complete':True,'models_executed':False,
        'root_commit':root_commit,'producer_sha256':h.sha((source/NAME).read_bytes()),'index_record':lf_record(source/INDEX),
        'summary':summary(rows),'parents':sorted(rows,key=lambda r:r['case_id']),
        'all_native_and_analysis_archives_fully_verified_at_collection':True,
        'dispatch_recheck':'sealed phase; direct Train metadata or explicit recovered-physics/original-Train proofs; no repeated CSV audit',
        'test_used_for_phase_selection':False}
    output.mkdir(parents=True);(output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return result


def admit(source,root_commit,data,phase_path,seal):
    pointer=h.verified_pointer(data,phase_path,seal,False);folder=h.member(data,pointer['attempt_relative']);result=h.read(folder/'result.json')
    checked_index(source)
    h.need(result.get('kind')==KIND and result.get('schema_version') in (1,2) and result.get('analysis_complete') is True and
        result.get('root_commit')==root_commit and result.get('producer_sha256')==h.sha((source/NAME).read_bytes()) and
        result.get('index_record')==lf_record(source/INDEX) and result.get('models_executed') is False and
        result.get('all_native_and_analysis_archives_fully_verified_at_collection') is True and
        result.get('test_used_for_phase_selection') is False,'main_phase_wrong_or_unregistered_campaign')
    h.need(summary(result['parents'])==result['summary'],'main_phase_changed_summary')
    recovered=[r for r in result['parents'] if r.get('provenance_kind')=='physical_reconstruction_v1']
    h.need(bool(recovered)==(result['schema_version']==2),'main_phase_provenance_schema_mismatch')
    if recovered:
        from Scripts.StructTrain.AxoneTimeLearner.main_recovered_training import admit_rows
        admit_rows(source,data,recovered)
    for row in result['parents']:
        if row.get('provenance_kind')=='physical_reconstruction_v1':continue
        h.need(len(row['proof_files'])==6 and len({r['archive_relative'] for r in row['proof_files']})==6,
            'main_phase_missing_parent_proof')
        for record in row['proof_files']:
            h.need(file_record(h.member(data,record['archive_relative']))=={k:record[k] for k in ('bytes','sha256')},
                'main_phase_parent_metadata_changed')
        for key in ('native_pointer','analysis_pointer'):
            record=row[key];path=h.member(data,record['archive_relative'])
            h.need(file_record(path)=={k:record[k] for k in ('bytes','sha256')} and
                h.read(path)['manifest']['sha256']==record['manifest_sha256'],'main_phase_parent_pointer_changed')
        native=h.read(h.member(data,row['native_pointer']['archive_relative']))
        analysis=h.read(h.member(data,row['analysis_pointer']['archive_relative']))
        h.checked_status(native['status'],True);h.checked_status(analysis['status'],False)
        gate=h.member(data,native['attempt_relative']);audit=h.member(data,analysis['attempt_relative'])
        expected={row['native_pointer']['archive_relative'],row['analysis_pointer']['archive_relative'],
            (audit/'result.json').relative_to(data).as_posix(),(gate/'result.json').relative_to(data).as_posix(),
            (gate/'runtime.json').relative_to(data).as_posix(),(gate/'native-gate/native.xml').relative_to(data).as_posix()}
        h.need({r['archive_relative'] for r in row['proof_files']}==expected,'main_phase_borrowed_proof_files')
        checked=h.read(audit/'result.json');terminal=h.read(gate/'result.json');runtime=h.read(gate/'runtime.json')
        h.need(checked['kind']=='axone_main_training_analysis' and checked['analysis_complete'] is True and
            checked['native_execution_verified'] is True and checked['classification_evaluated'] is False and
            checked['case_id']==row['case_id'] and checked['input_manifest_sha256']==native['manifest']['sha256'] and
            checked['producer_sha256']==h.sha((source/(h.SCRIPTS+'Analyze-Server15MainTraining.py')).read_bytes()) and
            checked['training']['exact'] is row['training_complete'] and checked['training']['state']==row['state'] and
            checked['training']['presentations']==row['presentations'] and
            terminal['selected_test_id']=='P4Main/AxoneMainStudy.TrainAndExportDeclaredCondition/'+row['case_id'] and
            terminal['complete'] is True and terminal['native_checks_passed'] is True and
            runtime['source_closure']['root']['head']==root_commit,'main_phase_parent_result_does_not_match')
    return {'kind':'axone_main_canonical_phase_admission','schema_version':1,'complete':True,
        'root_commit':root_commit,'phase_pointer':pointer_record(data,phase_path,pointer),'summary':result['summary'],
        'metadata_rechecked':True,'raw_csv_reaudited_during_dispatch':False,
        'external_inputs':[{'name':'main_canonical_phase_pointer','path':str(Path(phase_path).resolve(strict=True)),**file_record(phase_path)},
            {'name':'main_canonical_phase_result','path':str(folder/'result.json'),**file_record(folder/'result.json')}]}


def require_phase(source,root_commit,data,case_id,phase_path,seal,canonical_only=False):
    index=checked_index(source);config,condition=checked_configuration(source,index,case_id)
    if condition['initial_state']['seed_index'] is None:
        h.need(phase_path is None,'main_phase_canonical_case_cannot_borrow_a_phase');return None
    h.need(not canonical_only,'main_canonical_executor_does_not_start_heterogeneous_phase')
    h.need(phase_path is not None,'main_phase_heterogeneous_case_requires_real_canonical_phase')
    return admit(source,root_commit,data,phase_path,seal)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','output','archive-adapter'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--analysis-pointers',type=Path,nargs='+',required=True)
    p.add_argument('--recovery-analysis-pointer',type=Path)
    a=p.parse_args();source=a.source_root.resolve(strict=True);data=a.data_root.resolve(strict=True)
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    h.need(subprocess.check_output([git,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(source),'rev-parse','HEAD']).decode().strip()==a.root_commit,
        'main_phase_exact_frozen_source_required')
    h.need(a.archive_adapter.read_bytes()==(source/(h.SCRIPTS+'Seal-Server15Attempt.py')).read_bytes(),
        'main_phase_unregistered_archive_adapter')
    seal=h.load('main_phase_collection_seal',a.archive_adapter)
    data,_,_=seal.root_identity(data,h.ARCHIVE)
    output=a.output.resolve()
    h.need(output.is_relative_to(data/'Experiments') and not output.exists(),'main_phase_fresh_external_analysis_required')
    try:result=collect(source,a.root_commit,data,a.analysis_pointers,seal,output,a.recovery_analysis_pointer)
    except Exception:
        output.mkdir(parents=True,exist_ok=True)
        result={'kind':KIND,'schema_version':1,'analysis_complete':False,'models_executed':False,
            'root_commit':a.root_commit,'producer_sha256':h.sha(Path(__file__).read_bytes()),'error':traceback.format_exc()}
        (output/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'summary':result.get('summary'),'models_executed':False}))
    return 0 if result['analysis_complete'] else 1


if __name__=='__main__':raise SystemExit(main())
