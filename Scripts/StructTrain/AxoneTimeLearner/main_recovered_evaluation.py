"""Bind accepted recovered physics to original Train reports for main P6.

No model executes here. Reconstruction Native and its physical audit are
distinct from the original failed Train Native and accepted Train readback.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import main_evaluation_lineage as h
from . import main_recovered_training as recovered

KIND=recovered.KIND
PAYLOAD_KEYS=('encoding','stored_bytes','stored_sha256','raw_bytes','raw_sha256')


def pointer_record(data,path):
    pointer=h.read(path)
    return dict(archive_relative=Path(path).relative_to(data).as_posix(),
        **recovered.file_record(path),manifest_sha256=pointer['manifest']['sha256'])


def file_record(data,path):
    return dict(data_relative_path=Path(path).relative_to(data).as_posix(),**recovered.file_record(path))


def collect(source,data,seal,analysis_path):
    """Verify all ten actual recoveries; return explicit P6 parent bindings."""
    source=Path(source).resolve(strict=True);data=Path(data).resolve(strict=True)
    rows=recovered.collect(source,data,seal,analysis_path)
    recovered.admit_rows(source,data,rows)
    native_path=h.member(data,recovered.NATIVE);analysis_path=h.member(data,recovered.ANALYSIS)
    np=h.read(native_path);ap=h.read(analysis_path);gate=h.member(data,np['attempt_relative'])
    folder=h.member(data,ap['attempt_relative']);audit=h.read(folder/'result.json')
    by_id={v['case_id']:v for v in audit['cases']}
    compiled=Path(r'C:\Projects\nmsdk-axone-sdks')/recovered.COMPILED[:8]
    original_pointer,original=recovered.r.parents(compiled,data,verify=False)
    originals={v['case_id']:v for v in original['cases']}
    protocol=h.read(gate/'source-protocol.json')
    declared={r['workspace_path']:r for r in protocol['source_records']}
    codec=h.load('recovered_eval_payloads',source/h.SCRIPTS/'Analyze-Server15CanonicalStudy.py')
    result={}
    for row in rows:
        selected=row['case_id'];accepted=by_id[selected]
        config=recovered.r.condition(compiled,data,original_pointer,originals[selected])
        physical=row['physical_archive']
        archive_record=dict(data_relative_path=physical['archive_relative'],**{k:physical[k]for k in PAYLOAD_KEYS})
        original_report=config['original_training_report'];report_path=Path(original_report['path']).resolve(strict=True)
        training_record=dict(data_relative_path=report_path.relative_to(data).as_posix(),encoding=original_report['encoding'],
            stored_bytes=original_report['bytes'],stored_sha256=original_report['sha256'],
            raw_bytes=original_report['raw_bytes'],raw_sha256=original_report['raw_sha256'])
        def payload(record):
            path=h.member(data,record['data_relative_path'])
            return codec.payload(path.parent,dict(path=path.name,**{k:record[k]for k in PAYLOAD_KEYS}))
        archive_raw=payload(archive_record);training_raw=payload(training_record)
        archive=json.loads(archive_raw);training=json.loads(training_raw)
        h.need(training['run_id']==selected and training['training_complete'] is row['training_complete'] and
            training['state']==row['state'] and training['actual_presentations']==row['presentations'] and
            archive['sha256']==accepted['reconstructed_archive']['sha256'] and
            archive['lineage']['training_report_sha256']==h.sha(training_raw) and
            archive['lineage']['source_input_fingerprint_sha256']==config['source_input_fingerprint_sha256'] and
            archive['training_attested'] is False and archive['dynamic_checkpoint'] is False,
            'recovered_eval_original_outcome_or_physics_changed')
        old_native=h.member(data,row['original_native_pointer']['archive_relative'])
        readback_path=data/recovered.r.POINTER;readback_result=data/recovered.r.READBACK/'result.json'
        evidence=dict(original_train_root=recovered.r.PARENT,compiled_recovery_root=recovered.COMPILED,
            native_case_id=row['native_case_id'],original_native_pointer=pointer_record(data,old_native),
            original_readback_pointer=pointer_record(data,readback_path),
            original_readback_result=file_record(data,readback_result),
            original_native_failure_promoted=False,new_training=False,dynamic_checkpoint=False)
        binding=dict(provenance_kind=KIND,analysis_complete=True,case_id=selected,
            training_complete=row['training_complete'],training_state=row['state'],training_presentations=row['presentations'],
            source_input_fingerprint_sha256=config['source_input_fingerprint_sha256'],
            native_pointer=pointer_record(data,native_path),analysis_pointer=pointer_record(data,analysis_path),
            archive=archive_record,training_report=training_record,training_analysis=file_record(data,folder/'result.json'),
            recovery_evidence=evidence)
        condition=h.source_document(compiled,declared,row['scientific_identity']['source_condition_record'])
        corpus=h.read(compiled/condition['corpus_record']['workspace_path'])
        result[selected]=dict(binding=binding,
            parent=dict(pointer=np,pointer_path=native_path,gate=gate,protocol=protocol,case_id=selected),
            analysis=dict(pointer=ap,pointer_path=analysis_path,folder=folder,result=audit,source=compiled,declared=declared),
            source_isi_s=corpus['target']['isi_s'],archive_raw=archive_raw,training_raw=training_raw,
            extra_external_inputs=[('original_training_native_pointer',old_native),
                ('original_training_readback_pointer',readback_path),('original_training_readback_result',readback_result)])
    h.need(set(result)==set(recovered.r.IDS),'recovered_eval_exact_ten_required')
    return result


def resolve(source,data,seal,case_id,binding):
    h.need(binding.get('provenance_kind')==KIND and case_id in recovered.r.IDS,
        'recovered_eval_declared_finite_parent_required')
    actual=collect(source,data,seal,data/recovered.ANALYSIS)[case_id]
    h.need(actual['binding']==binding,'recovered_eval_bound_parent_changed')
    return actual


def lineage_parents(binding):
    """Archive training lineage points to Train/readback, never reconstruction."""
    if binding.get('provenance_kind')==KIND:
        e=binding['recovery_evidence']
        h.need(e['new_training'] is False and e['dynamic_checkpoint'] is False and
            e['original_native_failure_promoted'] is False and e['original_train_root']==recovered.r.PARENT and
            e['original_native_pointer']['manifest_sha256']!=binding['native_pointer']['manifest_sha256'],
            'recovered_eval_original_training_lineage_required')
        return (e['original_native_pointer']['manifest_sha256'],e['original_readback_pointer']['manifest_sha256'])
    h.need(binding.get('provenance_kind','direct_training_v1') in ('direct_training_v1','retained_training_payload_v1'),
        'main_eval_unknown_parent_provenance')
    return binding['native_pointer']['manifest_sha256'],binding['analysis_pointer']['manifest_sha256']


def admission_fixture(data,entries,selected='axone_span25_c25pf_ns_canonical_b128'):
    """Small actual metadata fixture; it contains no graph or trace payload."""
    entry=entries[selected];binding=entry['binding']
    evidence=binding['recovery_evidence'];archive=json.loads(entry['archive_raw'])
    return dict(kind='axone_recovered_evaluation_parent_fixture',schema_version=1,
        models_executed=False,scientific_execution_authorized=False,
        scope='Actual sealed metadata; archive reduced to the three fields consumed by the declaration validator.',
        binding=binding,native=entry['parent']['pointer'],analysis=entry['analysis']['pointer'],
        checked=entry['analysis']['result'],
        original_native=h.read(h.member(data,evidence['original_native_pointer']['archive_relative'])),
        readback_pointer=h.read(h.member(data,evidence['original_readback_pointer']['archive_relative'])),
        readback=h.read(h.member(data,evidence['original_readback_result']['data_relative_path'])),
        archive={k:archive[k] for k in ('sha256','training_attested','dynamic_checkpoint')})
