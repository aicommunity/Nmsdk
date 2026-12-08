"""Read a genuine retained post-Cal parent for Python/C++ cold import.

The new failed-original status is deliberately distinct from g00's unknown
runtime status and from an accepted Native. Nothing here closes global P6/P7.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path

import distributed_main_completion as c
import main_evaluation_lineage as h
import retained_postcal_parent as documents
import retained_postcal_state as states

SDK = c.SDKS / states.ROOT[:8]
NATIVE_ADAPTER = dict(path=str(SDK / (h.SCRIPTS+'Seal-Server15Attempt.py')),
    bytes=26337,sha256='4a035a2bb11a6c6be6d5aa0ebf1dcc0fea4a76105a0c0ffe0233f67ba0b4b973')
CODEC = dict(path=str(SDK / (h.SCRIPTS+'Analyze-Server15CanonicalStudy.py')),
    bytes=27615,sha256='6d949508c96569f1c724e9ac5c9e276c6660e61511c7be69d8402a759d2f6150')


def need(value, reason):
    if not value:
        raise ValueError('retained_postcal_import_' + reason)


def read(path,maximum=64*1024**2):
    path=Path(path);need(0<path.stat().st_size<=maximum,'metadata_budget')
    return json.loads(path.read_bytes())


def actual(ref):
    path=Path(ref['path'])
    need(c.record(path)=={k:ref[k] for k in ('bytes','sha256')},'actual_file_record')
    return path


def original_status(status,ordinal):
    """Keep actual captured runtime for 60..68 and missing metadata for 69."""
    need(type(ordinal) is int and 60<=ordinal<70 and status.get('role')=='native'
         and status.get('native_checks_passed') is False
         and status.get('process_closure')=='bound_windows_job_closed','closed_failed_original')
    process=status['process_evidence']
    need(process.get('execution')=='process_error','original_process_error')
    if ordinal<69:
        need(status.get('complete') is True and status.get('validity')=='valid'
             and process.get('runtime_provenance')=='loaded_files_captured'
             and process.get('cooperative_capture')=='completed','original_captured_runtime')
    else:
        need(status.get('complete') is False and status.get('validity') is None
             and process.get('validity')=='invalid_or_incomplete'
             and process.get('runtime_provenance') is None
             and process.get('cooperative_capture') is None,'original_missing_runtime_metadata')


def pointer(data,ref,adapter,ordinal,full):
    path=actual(ref);need(path.is_relative_to(data),'original_pointer_scope')
    value=read(path,1024**2)
    need(value['archive_id']==c.ARCHIVE and value['volume_serial']=='CC129017','archive_identity')
    original_status(value['status'],ordinal)
    manifest=c.member(data,value['manifest_relative'])
    need(c.record(manifest)=={k:value['manifest'][k] for k in ('bytes','sha256')},'original_manifest')
    if full:
        with contextlib.redirect_stdout(io.StringIO()):
            adapter.verify(argparse.Namespace(data_root=data,archive_id=c.ARCHIVE,verify_pointer=path,
                maximum_bytes=64*1024**3,maximum_files=1000000))
    return value


def identity_member(data,proof,path):
    path=Path(path)
    ref=dict(data_relative_path=path.relative_to(data).as_posix(),encoding='identity',
        **{'stored_'+k:v for k,v in c.record(path).items()},
        **{'raw_'+k:v for k,v in c.record(path).items()})
    c.artifact_member(data,proof,ref)
    return ref


def semantic(state,native_status,job,partial,condition,corpus,study,imported,lock,archive,
             calibration,physical,records,canonical,threshold):
    original_status(native_status,state['ordinal'])
    need(job.get('execution')=='process_error' and type(job.get('returncode')) is int
         and job['returncode']==1 and job.get('all_processes_closed') is True
         and job.get('descendants_terminated') is False,'original_closed_error_not_success')
    summary=documents.audit_documents(condition,corpus,study,imported,lock,archive,
        calibration,partial,physical,records,canonical,threshold)
    need(summary['case_id']==state['model_id'] and condition['id']==state['model_id']
         and summary['original_complete_numeric_windows']==state['original_complete_numeric_windows']
         and summary['original_missing_windows']==state['original_missing_windows']
         and summary['original_rejected_windows']==state['original_rejected_windows']
         and summary['original_clock_gaps']==state['original_clock_gaps']
         and summary['original_reconstruction_field']==state['original_reconstruction_field'],
         'same_original_partial_observations')
    return summary


def read_parent(data,state,policy,canonical,full=False):
    """Read actual metadata; full=False can never authorize model execution."""
    need(type(full) is bool,'explicit_inventory_mode')
    data=Path(data).resolve(strict=True);need(str(data)==states.DATA,'archive_root')
    ref=state['audit_reference']
    owner=read(actual(ref['owner']),1024**2);proof=read(actual(ref['proof']),1024**2)
    rows=states.audit(owner,proof,ref)
    selected=[r for r in rows if r['case_id']==state['model_id']]
    need(len(selected)==1 and states.state(ref,selected[0])==state,'exact_derived_state')
    need(policy.get('kind')=='axone_retained_postcal_documents_audit_protocol'
         and policy.get('schema_version')==2 and policy.get('compiled_root_commit')==states.ROOT,
         'original_audit_policy')
    cases=[r for r in policy['cases'] if r['case_id']==state['model_id'] and r['ordinal']==state['ordinal']]
    need(len(cases)==1,'original_policy_case')
    case=cases[0]
    need(case['analysis_pointer']==state['existing_numeric_pointer']
         and case['analysis_result']==state['existing_numeric_result'],'same_numeric_reader_records')
    seal=h.load('postcal_import_native_adapter',actual(NATIVE_ADAPTER))
    analysis_seal=h.load('postcal_import_analysis_adapter',actual(case['analysis_adapter']))
    codec=h.load('postcal_import_codec',actual(CODEC))
    native_path=actual(state['original_native_pointer'])
    native=pointer(data,state['original_native_pointer'],seal,state['ordinal'],full)
    numeric_path=actual(state['existing_numeric_pointer'])
    numeric_ref=c.pointer_ref(data,numeric_path)
    numeric=c.pointer(data,numeric_ref,analysis_seal,'analysis',full=full)
    result_path=actual(state['existing_numeric_result'])
    need(result_path==c.member(data,numeric['attempt_relative'])/'result.json','numeric_result_member')
    partial=read(result_path);partial_ref=identity_member(data,numeric,result_path)
    job_path=actual(state['original_native_job_record'])
    job_ref=identity_member(data,native,job_path);job=read(job_path)
    gate=c.member(data,native['attempt_relative'])
    folder=gate/'native-gate/native/AxoneMainEvaluation'/state['model_id']
    study_ref=identity_member(data,native,folder/'study.json');study=read(folder/'study.json')
    records=study['artifacts'];need(len({r['path'] for r in records})==len(records),'unique_artifacts')
    refs={}
    def document(name):
        row=documents.artifact(records,name)
        item=dict(data_relative_path=(folder/row['path']).relative_to(data).as_posix(),
            **{k:row[k] for k in ('encoding','raw_bytes','raw_sha256','stored_bytes','stored_sha256')})
        c.artifact_member(data,native,item);refs[name]=item
        if name in state['artifacts']:need(item==state['artifacts'][name],'same_frozen_artifact')
        return json.loads(codec.payload(folder,row))
    condition=document('condition.json');corpus=document('corpus.json')
    imported=document('imported-identity.json');lock=document('pre-test-lock.json')
    archive=document('evaluation-archive.json');calibration=document('calibration.json')
    physical=document('test0-physical.json')
    source,declared=h.checked_source(dict(gate=gate,protocol=read(gate/'source-protocol.json')))
    need(source==SDK,'actual_original_source')
    selector=read(source/(h.BASE+'P6/main-axone-evaluation-index.json'))
    need(condition==h.source_document(source,declared,selector['configurations'][state['model_id']])
         and corpus==h.source_document(source,declared,condition['corpus_record']),'published_source_inputs')
    summary=semantic(state,native['status'],job,partial,condition,corpus,study,imported,lock,archive,
        calibration,physical,records,canonical,codec.snapshot_threshold(physical['receiver_model_identity']))
    for r in (ref['owner'],ref['proof'],state['original_native_pointer'],state['existing_numeric_pointer'],
              state['existing_numeric_result'],state['original_native_job_record']):actual(r)
    return dict(state=state,summary=summary,native=native,native_reference=c.pointer_ref(data,native_path),
        numeric=numeric,numeric_reference=numeric_ref,partial=partial,condition=condition,corpus=corpus,
        study=study,lock=lock,archive=archive,calibration=calibration,imported=imported,physical=physical,
        original_job=job,artifacts=refs,study_reference=study_ref,partial_reference=partial_ref,
        original_job_reference=job_ref,numeric_adapter=case['analysis_adapter'],
        full_original_archive_inventories_verified=full,models_executed=False,
        cold_import_verified=False,p7_parent_admitted=False)
