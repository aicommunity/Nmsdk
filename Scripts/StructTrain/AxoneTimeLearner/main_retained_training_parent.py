"""Finite physical P6 parents whose original Train runtime capture is unknown.

No original failure is promoted and no Train is repeated. Fresh P6 imports,
Cal/Test and runtime capture are separate observations of the retained graph.
"""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess

from . import main_evaluation_lineage as h

KIND='retained_training_payload_v1'
TRAIN_ROOT='11b4de07979ee7cf3f16d844e80a670a31b5f70a'
READER_ROOT='87247e0f0a0e26de7b0ac83597b2523832623dd8'
READER_SHA='a098161a53d6f8307388190308ec7704cf3edc34db7c5ec4a64624c645c20992'
CASES={
 'axone_span200_c25pf_ns_hetero_s04_b2048':('am-11b4de07-189-01','8064c4f69662ea6f7f5f8e01d1e3752a4ff1b169df1a79733b939303548f204f','984d78317c452d18121436834ee94af69cbd7acd1a9554a268f2d750804283a7'),
 'axone_span200_c25pf_ns_hetero_s05_b2048':('am-11b4de07-190-01','bc0c3bdde5efefa9d9487b0b38180af5832ef958fae9b3e2dfb59ae9e100510b','e6be30ec72494747af8d63b2d789b5d33678035cb88de708ff7fddc7cc5c494e')}
PAYLOAD_KEYS=('encoding','stored_bytes','stored_sha256','raw_bytes','raw_sha256')


def file_record(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=h.sha(raw))

def pointer_record(data,path):
    pointer=h.read(path);return dict(archive_relative=Path(path).relative_to(data).as_posix(),
        **file_record(path),manifest_sha256=pointer['manifest']['sha256'])

def validate_metadata(binding,native,analysis,checked,archive):
    selected=binding['case_id'];h.need(selected in CASES,'retained_parent_finite_two_cases_required')
    attempt,native_manifest,analysis_manifest=CASES[selected];status=native['status'];p=status['process_evidence']
    h.need(binding['provenance_kind']==KIND and binding['training_native_execution_verified'] is False and
        binding['diagnostic_due_to_parent_capture'] is True and binding['analysis_complete'] is True and
        native['manifest']['sha256']==native_manifest and analysis['manifest']['sha256']==analysis_manifest and
        binding['native_pointer']['manifest_sha256']==native_manifest and
        binding['analysis_pointer']['manifest_sha256']==analysis_manifest and
        native['attempt_relative']=='NativeChecks/'+attempt and status['role']=='native' and
        status['native_checks_passed'] is False and status['complete'] is True and
        status['process_closure']=='bound_windows_job_closed' and p['execution']=='process_error' and
        p['validity']=='invalid_or_incomplete' and p['runtime_provenance'] is None and p['cooperative_capture'] is None and
        analysis['status']['role']=='analysis' and analysis['status']['analysis_complete'] is True,
        'retained_parent_original_capture_must_remain_unknown')
    e=binding['retained_evidence'];bundle=checked['input_bundle'];process=checked['original_process']
    h.need(e['original_training_root']==TRAIN_ROOT and e['payload_reader_root']==READER_ROOT and
        e['original_native_failure_promoted'] is False and e['new_training'] is False and e['model_reconstructed'] is False and
        e['original_runtime_capture_verified'] is False and e['original_inner_inputs_after_present'] is False and
        checked['kind']=='axone_capture_failed_training_payload_analysis' and checked['analysis_complete'] is True and
        checked['training_payload_audit_complete'] is True and checked['native_execution_verified'] is False and
        checked['original_native_failure_promoted'] is False and checked['new_training_performed'] is False and
        checked['model_executed'] is False and checked['classification_evaluated'] is False and
        checked['case_id']==selected and checked['source_manifest_sha256']==native_manifest and
        checked['producer_sha256']==READER_SHA and checked['original_native_status']==status and
        bundle['original_inner_before_present'] is True and bundle['original_inner_after_present'] is False and
        bundle['full_original_inner_input_capture_verified'] is False and bundle['saved_staged_copy_equal'] is True and
        process['all_processes_closed'] is True and process['execution']=='process_error' and
        process.get('runtime_provenance') is None and process.get('cooperative_capture') is None and
        '[Errno 13] Permission denied:' in process['reason'] and process['reason'].endswith("capture-ready.json'"),
        'retained_parent_limited_readback_scope_changed')
    h.need(checked['training']['exact'] is binding['training_complete'] and
        checked['training']['state']==binding['training_state'] and
        checked['training']['presentations']==binding['training_presentations'] and
        checked['archive']['sha256']==archive['sha256'] and checked['archive']['matches_final_training_nodes'] is True and
        archive['training_attested'] is False and archive['dynamic_checkpoint'] is False,
        'retained_parent_graph_or_observed_outcome_changed')


def collect(source,data,seal):
    source=Path(source).resolve(strict=True);data=Path(data).resolve(strict=True);result={}
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    reader=subprocess.check_output([git,'-C',str(source),'show',READER_ROOT+':'+h.SCRIPTS+'Analyze-Server15CaptureFailedTraining.py'],creationflags=0x08000000)
    h.need(h.sha(reader)==READER_SHA,'retained_parent_reader_not_published')
    for selected,(attempt,native_hash,analysis_hash) in CASES.items():
        np=data/'Seals'/attempt/'pointer.archive.json';ap=data/'Seals'/(attempt+'-payload-analysis-02')/'pointer.archive.json'
        for path in (np,ap):
            with redirect_stdout(io.StringIO()):seal.verify(argparse.Namespace(data_root=data,archive_id=h.ARCHIVE,
                verify_pointer=path,maximum_bytes=16*1024**3,maximum_files=30000))
        native=h.read(np);analysis=h.read(ap)
        h.need(native['manifest']['sha256']==native_hash and analysis['manifest']['sha256']==analysis_hash,
            'retained_parent_accepted_manifest_changed')
        gate=h.member(data,native['attempt_relative']);folder=h.member(data,analysis['attempt_relative']);checked=h.read(folder/'result.json')
        protocol=h.read(gate/'source-protocol.json');parent=dict(pointer=native,pointer_path=np,gate=gate,protocol=protocol,case_id=selected)
        original_source,declared=h.checked_source(parent)
        runtime=h.read(gate/'runtime.json');h.need(runtime['source_closure']['root']['head']==TRAIN_ROOT,'retained_parent_training_source_changed')
        codec=h.load('retained_parent_codec',original_source/h.SCRIPTS/'Analyze-Server15CanonicalStudy.py')
        study_folder=gate/'native-gate/native/AxoneMainTraining'/selected;study=h.read(study_folder/'study.json')
        records={r['path']:r for r in study['artifacts']}
        h.need(study['complete'] is True and study['id']==selected and len(records)==len(study['artifacts']),
            'retained_parent_study_incomplete')
        def payload(name):
            keys=[v for v in (name,name+'.zlib') if v in records];h.need(len(keys)==1,'retained_parent_payload_inventory')
            r=records[keys[0]];raw=codec.payload(study_folder,r)
            return raw,dict(data_relative_path=(study_folder/r['path']).relative_to(data).as_posix(),**{k:r[k] for k in PAYLOAD_KEYS})
        archive_raw,archive_record=payload('learned-archive.json');training_raw,training_record=payload('training.json')
        archive=json.loads(archive_raw);training=json.loads(training_raw)
        h.need(archive['lineage']['training_report_sha256']==h.sha(training_raw) and training['run_id']==selected,
            'retained_parent_archive_training_lineage_changed')
        h.need(training['training_complete'] is checked['training']['exact'] and
            training['state']==checked['training']['state'] and training['actual_presentations']==checked['training']['presentations'],
            'retained_parent_training_report_changed')
        binding=dict(provenance_kind=KIND,analysis_complete=True,case_id=selected,training_native_execution_verified=False,
            diagnostic_due_to_parent_capture=True,training_complete=checked['training']['exact'],training_state=checked['training']['state'],
            training_presentations=checked['training']['presentations'],source_input_fingerprint_sha256=archive['lineage']['source_input_fingerprint_sha256'],
            native_pointer=pointer_record(data,np),analysis_pointer=pointer_record(data,ap),archive=archive_record,training_report=training_record,
            training_analysis=dict(data_relative_path=(folder/'result.json').relative_to(data).as_posix(),**file_record(folder/'result.json')),
            retained_evidence=dict(original_training_root=TRAIN_ROOT,payload_reader_root=READER_ROOT,
                original_native_failure_promoted=False,new_training=False,model_reconstructed=False,
                original_runtime_capture_verified=False,original_inner_inputs_after_present=False))
        validate_metadata(binding,native,analysis,checked,archive)
        result[selected]=dict(binding=binding,parent=parent,
            analysis=dict(pointer=analysis,pointer_path=ap,folder=folder,result=checked,source=original_source,declared=declared),
            source_isi_s=checked['source_domain']['source_isi_s'],archive_raw=archive_raw,training_raw=training_raw,extra_external_inputs=[])
    return result


def resolve(source,data,seal,case_id,binding):
    h.need(binding.get('provenance_kind')==KIND and case_id in CASES,'retained_parent_finite_binding_required')
    actual=collect(source,data,seal)[case_id];h.need(actual['binding']==binding,'retained_parent_bound_input_changed');return actual


def admission_fixture(entry):
    """Real sealed metadata, with only the graph fields used by the C++ check."""
    archive=json.loads(entry['archive_raw']);checked=entry['analysis']['result']
    names=('kind','analysis_complete','training_payload_audit_complete','native_execution_verified','original_native_failure_promoted',
        'new_training_performed','model_executed','classification_evaluated','case_id','source_manifest_sha256','producer_sha256',
        'original_native_status','input_bundle','original_process','training','archive')
    return dict(kind='axone_retained_training_parent_fixture',schema_version=1,models_executed=False,
        scientific_execution_authorized=False,binding=entry['binding'],native=entry['parent']['pointer'],analysis=entry['analysis']['pointer'],
        checked={k:checked[k] for k in names},archive={k:archive[k] for k in ('sha256','training_attested','dynamic_checkpoint')})
