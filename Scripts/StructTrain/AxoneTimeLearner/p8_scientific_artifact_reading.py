"""Bound scientific P8 study artifacts and actual post-Cal export/freeze.

No models, training, calibration or Test. Byte/semantic export consistency is
distinct from full Train/Cal reading, native provenance and cold import.
"""
import math
from pathlib import Path
import re

from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import (
    raw_file,regular,strict_json,unpack,sha,identity)
from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

MIB=1024**2
JSON_FIELDS={'path','stored_bytes','stored_sha256','raw_bytes','raw_sha256','encoding'}
FRAME_FIELDS={'path','stored_bytes','stored_sha256','raw_bytes','raw_sha256','encoding','frame_count','frame_raw_limit'}


def need(condition,reason):
    if not condition:raise ValueError('p8_scientific_artifact_'+reason)


def signature(value):return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None


def member(root,name):
    need(type(name) is str and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,255}',name) and '..' not in name,'flat_member_name')
    path=Path(root)/name;regular(path);return path


def validate_record(value):
    need(type(value) is dict and set(value) in (JSON_FIELDS,FRAME_FIELDS),'artifact_record_fields')
    need(type(value['raw_bytes']) is int and 0<value['raw_bytes']<=512*MIB and
        type(value['stored_bytes']) is int and 0<value['stored_bytes']<=528*MIB and
        all(signature(value[k]) for k in ('stored_sha256','raw_sha256')),'artifact_record_bounds')
    return value


def json_record(root,record,*,maximum=128*MIB):
    validate_record(record);need(set(record)==JSON_FIELDS,'JSON_record')
    path=member(root,record['path']);need(record['stored_bytes']<=maximum+16*MIB and record['raw_bytes']<=maximum,'JSON_bounded_size')
    raw=raw_file(path,maximum+16*MIB);need(len(raw)==record['stored_bytes'] and sha(raw)==record['stored_sha256'],'stored_JSON_bytes')
    if record['encoding']=='identity':
        need(record['raw_bytes']==len(raw) and record['raw_sha256']==sha(raw),'identity_JSON_bytes');return strict_json(raw)
    need(record['encoding']=='qt-qcompress-zlib-v1','JSON_encoding')
    return unpack(raw,record['raw_bytes'],record['raw_sha256'],maximum)


class Study:
    def __init__(self,root):
        self.root=Path(root);regular(self.root,directory=True)
        self.summary=strict_json(raw_file(member(root,'study.json'),16*MIB));self.records={};self.verified=set()
        values=self.summary.get('artifacts');need(type(values) is list and 0<len(values)<=10000,'bounded_artifact_inventory')
        for value in values:
            validate_record(value);name=value['path'];member(root,name)
            need(name not in self.records and name!='study.json','unique_artifact_name');self.records[name]=value
        self.namespace()

    def namespace(self):
        need({p.name for p in self.root.iterdir()}=={'study.json'}|set(self.records),'exact_flat_study_namespace')

    def named(self,name):
        selected=[n for n in (name,name+'.zlib') if n in self.records]
        need(len(selected)==1,'unique_declared_artifact:'+name);return self.records[selected[0]]

    def json(self,name,*,maximum=128*MIB):
        record=self.named(name);value=json_record(self.root,record,maximum=maximum);self.verified.add(record['path']);return value

    def accept_frame(self,record):
        need(record['path'] in self.records and record==self.records[record['path']],'frame_reference_matches_inventory')
        # A caller may use this after semantic dense reading. Rechecking bytes
        # here keeps this method safe without trusting a caller's boolean.
        reader=FramedArtifactReader(member(self.root,record['path']),record)
        for _ in reader.chunks():pass
        reader.verification();self.verified.add(record['path'])

    def remaining_bytes(self):
        for name,record in self.records.items():
            if name in self.verified:continue
            if record['encoding']=='qt-qcompress-frames-v1':self.accept_frame(record)
            else:self.json(name)
        self.namespace();need(self.verified==set(self.records),'all_declared_bytes_read')
        return dict(complete=True,files=len(self.records)+1,stored_bytes=sum(r['stored_bytes'] for r in self.records.values()),
            raw_bytes=sum(r['raw_bytes'] for r in self.records.values()),semantic_window_audits_not_attested=True)


def postcal_export(study,condition,*,retained_Cal=False):
    need(type(retained_Cal) is bool,'explicit_export_scope')
    expected='axone_p8_retained_training_Cal_continuation' if retained_Cal else 'axone_p8_private_training_calibration_run'
    need(study.summary['kind']==expected and study.summary['schema_version']==1 and
        study.summary['complete'] is True and study.summary['case_id']==condition['id'] and
        study.summary['scientific_P8_complete'] is study.summary['independent_Test_executed'] is False,'complete_TrainCal_capture_scope')
    if retained_Cal:need(study.summary['Train_reexecuted'] is False and study.summary['training_windows']==0,'retained_Cal_has_no_new_Train')
    need(study.json('case.json')==condition,'exact_actual_execution_case')
    manifest=study.json('export-manifest.json');freeze=study.json('evaluation-freeze.json')
    archive_record=study.named('frozen-archive.json');cal_record=study.named('frozen-calibration-report.json')
    archive=study.json('frozen-archive.json');cal=study.json('frozen-calibration-report.json')
    need(manifest['kind']=='axone_p8_actual_post_Cal_export' and manifest['schema_version']==1 and manifest['case_id']==condition['id'] and
        manifest['case_sha256']==digest(condition) and manifest['archive']==archive_record and manifest['calibration_report']==cal_record,'actual_export_manifest_binding')
    unsigned=dict(archive);unsigned.pop('sha256')
    need(archive['kind']=='axone_arbor_network_archive' and archive['schema_version']==1 and
        archive['dynamic_checkpoint'] is archive['training_attested'] is archive['classifier_attested'] is False and
        archive['lineage_role']=='external_reference_only' and archive['lineage']['run_id']==condition['id'] and
        archive['sha256']==manifest['archive_sha256']==digest(unsigned),'actual_full_archive_digest_and_scope')
    identity(archive['graph']['identity'])
    need(type(archive['class_definitions']) is list and archive['class_definitions'] and signature(archive['image_definitions_sha256']),'full_native_class_definitions_present')
    need(cal==study.json('calibration-report.json')==study.summary['calibration'] and cal['kind']=='axone_arbor_threshold_calibration' and
        cal['state']=='Finished' and cal['finished'] is True and cal['independent_test_performed'] is cal['training_attested'] is cal['full_P8_accepted'] is False,
        'actual_terminal_Cal_report')
    fp=manifest['fingerprints'];expected=condition['training_binding']['receiver_targets'];frozen=freeze['recipients'];recipients=cal['recipients']
    need(len(expected)==len(frozen)==len(recipients)==len(fp['recipients']),'full_final_recipient_roster')
    for own,saved,state,image in zip(expected,frozen,recipients,fp['recipients']):
        need(own['receiver_id']==saved['receiver_id']==state['receiver_id']==image['receiver_id'] and
            own['target_sample_id']==saved['target_sample_id']==state['target_sample_id'] and
            saved['model_sha256']==image['model_sha256'] and signature(saved['model_sha256']) and
            type(saved['threshold']) in (int,float) and math.isfinite(saved['threshold']) and saved['threshold']>0 and
            saved['threshold']==image['threshold']==state['current_threshold'] and saved['calibration_state']==state['state'] and
            state['state'] in ('Confirmed','NoMeasuredGap','CandidateRejected','ConfirmationFailed','BudgetExhausted','InvalidObservation'),'actual_frozen_recipient')
    need(freeze['kind']=='axone_p8_external_evaluation_freeze' and freeze['schema_version']==1 and freeze['run_id']==condition['id'] and
        freeze['source_evaluation_record']==condition['source_evaluation_record'] and
        freeze['export_manifest_sha256']==study.summary['export_manifest_sha256']==digest(manifest) and
        freeze['calibration_report_sha256']==digest(cal),'actual_external_freeze_binding')
    for key in ('tree_sha256','source_model_sha256','bindings_sha256'):
        need(signature(fp[key]) and fp[key]==freeze[key],'actual_component_fingerprint_'+key)
    need(fp['bindings_sha256']==digest(archive['bindings']) and manifest['training_report_sha256']==digest(study.json('training-report.json')),
        'bindings_and_closed_training_report')
    return dict(complete=True,artifact_export_integrity_complete=True,case_id=condition['id'],archive_sha256=archive['sha256'],
        export_manifest_sha256=digest(manifest),calibration_report_sha256=digest(cal),freeze_sha256=digest(freeze),
        recipient_states=[r['state'] for r in recipients],whole_TrainCal_semantics_accepted=False,
        native_cold_import_performed=False,native_XML_to_model_roundtrip_attested=False,
        independent_Test_performed=False,full_P8_accepted=False)
