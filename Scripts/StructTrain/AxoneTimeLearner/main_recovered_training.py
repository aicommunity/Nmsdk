"""Use ten accepted physical recoveries without promoting their failed Train Native.

The immutable recovery reader attests physics; the original sealed reader
attests Train outcomes. Neither is represented as a new successful Train.
"""
from __future__ import annotations

from pathlib import Path
import subprocess

from . import main_evaluation_lineage as h
from . import main_physical_recovery as r

KIND = 'physical_reconstruction_v1'
COMPILED = 'a11f0976b1cb67f5eb0fd626b1f8313591a9de86'
READER_ROOT = '9091a0fa2e047a1934c9d50245f14a7e1dba936f'
READER = h.SCRIPTS+'Analyze-Server15P4PhysicalRecovery.py'
ANALYSIS = 'Seals/physical-recovery-a11f0976-analysis-01/pointer.archive.json'
ANALYSIS_SHA = '1338b44a28001aa8a6ebf3a473cf9f31dc26666779aab8dbc5064958d1d3aca4'
RESULT_SHA = 'f22b70a09c1e9a64443f95a4247d1222ab77ee0a47035c6496e3f52d6f64408a'
NATIVE = 'Seals/physical-recovery-a11f0976-02/pointer.archive.json'
NATIVE_SHA = 'decf3b67d72eb3f93ebcb298dc79c3a72d3fd8b4c9d5d5b117c50d1755542cc5'
SCIENTIFIC_KEYS = ('id','controller_version','source_condition_record',
    'source_input_fingerprint_sha256','corpus_record','frequency_hz','end_tick',
    'receiver_reference','limits','counter_rule')


def scientific_identity(config):
    return {key:config[key] for key in SCIENTIFIC_KEYS}


def file_record(path):
    raw=Path(path).read_bytes()
    return dict(bytes=len(raw),sha256=h.sha(raw))


def relative_record(data,path):
    return dict(archive_relative=Path(path).resolve(strict=True).relative_to(data).as_posix(),**file_record(path))


def pointer_record(data,path,pointer):
    return dict(**relative_record(data,path),manifest_sha256=pointer['manifest']['sha256'])


def validate_rows(rows):
    """Finite schema check; never authorizes execution on its own."""
    h.need(len(rows)==10 and {v['case_id'] for v in rows}==set(r.IDS),'recovered_exact_ten_cases_required')
    for row in rows:
        small='_c25pf_' in row['case_id']
        h.need(row['provenance_kind']==KIND and row['original_train_root']==r.PARENT and
            row['state']==('Exact' if small else 'InvalidObservation') and
            row['training_complete'] is small and row['presentations']==(14 if small else 1) and
            row['original_native_failure_promoted'] is False and row['new_training'] is False and
            row['dynamic_checkpoint'] is False,'recovered_original_outcome_changed')
        h.need(row['native_pointer']['archive_relative']==NATIVE and row['native_pointer']['sha256']==NATIVE_SHA and
            row['analysis_pointer']['archive_relative']==ANALYSIS and row['analysis_pointer']['sha256']==ANALYSIS_SHA and
            row['native_case_id']==r.PREFIX+row['case_id'] and
            row['original_native_pointer']['sha256']!=NATIVE_SHA,'recovered_case_evidence_changed')


def collect(source,data,seal,analysis_path):
    """Verify accepted archives once and retain exact per-case metadata proofs."""
    source=Path(source).resolve(strict=True);data=Path(data).resolve(strict=True)
    analysis_path=Path(analysis_path).resolve(strict=True)
    h.need(analysis_path==h.member(data,ANALYSIS) and file_record(analysis_path)['sha256']==ANALYSIS_SHA,
        'recovered_unaccepted_analysis_pointer')
    ap=h.verified_pointer(data,analysis_path,seal,False);folder=h.member(data,ap['attempt_relative'])
    audit_path=folder/'result.json';audit=h.read(audit_path)
    h.need(file_record(audit_path)['sha256']==RESULT_SHA and audit['analysis_complete'] is True and
        audit['root_commit']==COMPILED and audit['recovered_cases']==10 and audit['new_training'] is False and
        audit['original_native_failure_promoted'] is False,'recovered_accepted_reader_changed')
    native_path=h.member(data,NATIVE)
    h.need(file_record(native_path)['sha256']==NATIVE_SHA and Path(audit['native_pointer']).resolve()==native_path,
        'recovered_native_pointer_changed')
    np=h.verified_pointer(data,native_path,seal,True);gate=h.member(data,np['attempt_relative'])
    runtime=h.read(gate/'runtime.json');compiled=Path(runtime['windows_source_root']).resolve(strict=True)
    h.need(runtime['source_closure']['root']['head']==COMPILED and
        compiled==Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED[:8],'recovered_compiled_source_identity')
    # Reuse the production source-closure checker; this is not a training Native.
    h.checked_source(dict(gate=gate,protocol=h.read(gate/'source-protocol.json')))
    git=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
    reader=subprocess.check_output([git,'-C',str(compiled),'show',READER_ROOT+':'+READER],creationflags=0x08000000)
    h.need(h.sha(reader)==audit['producer_sha256'],'recovered_unpublished_reader')
    parent,original=r.parents(compiled,data)
    h.need(parent['manifest']['sha256']==audit['parent_readback_manifest_sha256'],'recovered_original_readback_changed')
    index=h.read(source/h.BASE/'P4/main-axone-training-index.json')
    common=[analysis_path,audit_path,native_path,gate/'result.json',gate/'runtime.json',gate/'native-gate/native.xml',
        data/r.POINTER,data/r.READBACK/'result.json']
    rows=[];old_by_id={v['case_id']:v for v in original['cases']}
    for item in audit['cases']:
        selected=item['case_id'];old=old_by_id[selected]
        config=r.condition(compiled,data,parent,old)
        previous=h.read(compiled/config['original_configuration']['workspace_path'])
        current_path=h.member(source,index['configurations'][selected]['workspace_path']);current=h.read(current_path)
        h.need(scientific_identity(current)==scientific_identity(previous),'recovered_scientific_condition_changed')
        payload=gate/'native-gate/native/AxoneMainPhysicalRecovery'/selected/item['artifact']['path']
        h.need(file_record(payload)==dict(bytes=item['artifact']['stored_bytes'],sha256=item['artifact']['stored_sha256']),
            'recovered_physical_archive_changed')
        old_path=Path(old['native_pointer']['path']).resolve(strict=True);old_pointer=h.read(old_path)
        proofs=common+[old_path,Path(config['original_training_report']['path']),
            Path(config['observed_identities']['path'])]
        rows.append(dict(case_id=selected,provenance_kind=KIND,original_train_root=r.PARENT,
            state=item['original_training_state'],training_complete=item['original_training_state']=='Exact',
            presentations=item['original_presentations'],original_native_failure_promoted=False,new_training=False,
            dynamic_checkpoint=False,native_case_id=r.PREFIX+selected,
            native_pointer=pointer_record(data,native_path,np),analysis_pointer=pointer_record(data,analysis_path,ap),
            original_native_pointer=pointer_record(data,old_path,old_pointer),scientific_identity=scientific_identity(current),
            primary_claim=config['primary_claim'],
            physical_archive=dict(archive_relative=payload.relative_to(data).as_posix(),**item['artifact']),
            proof_files=[relative_record(data,p) for p in proofs]))
    validate_rows(rows)
    return rows


def admit_rows(source,data,rows):
    """Recheck retained metadata and physics; does not repeat the raw-wave audit."""
    validate_rows(rows);index=h.read(source/h.BASE/'P4/main-axone-training-index.json')
    ap=h.read(h.member(data,ANALYSIS));np=h.read(h.member(data,NATIVE));gate=h.member(data,np['attempt_relative'])
    result_path=h.member(data,ap['attempt_relative'])/'result.json'
    h.need(file_record(result_path)['sha256']==RESULT_SHA,'recovered_accepted_reader_changed')
    physical_by_id={v['case_id']:v for v in h.read(result_path)['cases']}
    compiled=Path(r'C:\Projects\nmsdk-axone-sdks')/COMPILED[:8]
    parent,original=r.parents(compiled,data,verify=False);old_by_id={v['case_id']:v for v in original['cases']}
    common=[h.member(data,ANALYSIS),result_path,h.member(data,NATIVE),gate/'result.json',gate/'runtime.json',
        gate/'native-gate/native.xml',data/r.POINTER,data/r.READBACK/'result.json']
    for row in rows:
        old=old_by_id[row['case_id']];config=r.condition(compiled,data,parent,old)
        old_path=Path(old['native_pointer']['path']).resolve(strict=True)
        expected=common+[old_path,Path(config['original_training_report']['path']),
            Path(config['observed_identities']['path'])]
        h.need(row['proof_files']==[relative_record(data,p) for p in expected] and
            row['original_native_pointer']==pointer_record(data,old_path,h.read(old_path)) and
            row['primary_claim']==config['primary_claim'],
            'recovered_original_evidence_does_not_match_case')
        for rec in row['proof_files']:
            h.need(file_record(h.member(data,rec['archive_relative']))=={k:rec[k] for k in ('bytes','sha256')},
                'recovered_parent_metadata_changed')
        for key in ('native_pointer','analysis_pointer','original_native_pointer'):
            rec=row[key];path=h.member(data,rec['archive_relative']);value=h.read(path)
            h.need(file_record(path)=={k:rec[k] for k in ('bytes','sha256')} and
                value['manifest']['sha256']==rec['manifest_sha256'],'recovered_parent_pointer_changed')
            if key=='original_native_pointer':
                h.need(value['status']['native_checks_passed'] is False and
                    value['status']['process_closure']=='bound_windows_job_closed','recovered_original_failure_promoted')
            else:h.checked_status(value['status'],key=='native_pointer')
        physical=row['physical_archive'];path=h.member(data,physical['archive_relative'])
        accepted=physical_by_id[row['case_id']]['artifact']
        expected_path=gate/'native-gate/native/AxoneMainPhysicalRecovery'/row['case_id']/accepted['path']
        h.need(physical==dict(archive_relative=expected_path.relative_to(data).as_posix(),**accepted),
            'recovered_physical_archive_does_not_match_case')
        h.need(file_record(path)==dict(bytes=physical['stored_bytes'],sha256=physical['stored_sha256']),
            'recovered_physical_archive_changed')
        config=h.read(h.member(source,index['configurations'][row['case_id']]['workspace_path']))
        h.need(scientific_identity(config)==row['scientific_identity'],'recovered_scientific_condition_changed')
    return dict(recovered_cases=10,new_training=False,original_native_failure_promoted=False)
