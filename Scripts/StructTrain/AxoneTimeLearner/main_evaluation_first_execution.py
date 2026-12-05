"""One first C++ execution after the ten registered, sealed pre-C++ failures."""
from __future__ import annotations
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace

from . import main_evaluation_claim as claims
from . import main_evaluation_lineage as h
from . import main_evaluation_matrix as matrix
from .windows_group_reservation import private,record

ORIGINAL_ROOT='0e7b1271b5339578553c04e29d41995f4ad7f8fa'
REGISTRATION=h.BASE+'P6/first-execution-after-0e7b1271-v1/registration.json'
REGISTRATION_SHA256='e641c0a780fb639fe885ab05bc66a9ce21f5bea9b2a17a49c215905886dc494c'
CLAIMS=Path(r'C:\Projects\nmsdk-axone-control\main-evaluation-claims-v1')
RECEIPT='first-cpp-execution.json'


def need(value,reason):
    if not value:raise ValueError('main_eval_first_execution_'+reason)


def original_metadata(case_id,attempt,key,identity,group,run,claim,native,pointer,dispatch):
    """Pure checks; hashes and archive verification are performed by evidence()."""
    need(group.get('finished')is True and group.get('all_owned_worker_jobs_closed')is True and
        group.get('native_group_complete')is False and group.get('root_commit')==ORIGINAL_ROOT,'group_not_closed_failure')
    need(run.get('all_owned_worker_jobs_closed')is True and run.get('all_workers_completed')is False and
        set(run.get('workers',{}))==set(group.get('cases',{})) and len(run['workers'])==10,'ten_closed_workers_required')
    for job in run['workers'].values():
        need(job.get('execution')=='process_error'and job.get('validity')=='valid'and job.get('returncode')==1 and
            job.get('all_processes_closed')is True and job.get('descendants_terminated')is False,'worker_closure')
    need(claim.get('kind')=='axone_main_evaluation_dispatch_claim'and claim.get('claim_key')==key and
        claim.get('primary_identity')==identity and claim.get('root_commit_at_dispatch')==ORIGINAL_ROOT and
        claim.get('attempt_id')==attempt and claim.get('expiry_releases_claim')is False and
        claim.get('metadata_change_releases_claim')is False,'original_claim_changed')
    need(native.get('source_commit')==ORIGINAL_ROOT and native.get('complete')is False and
        native.get('native_checks_passed')is False and native.get('error')=='native_input_bundle_helper_not_declared'and
        native.get('selected_test_id')=='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'+case_id,
        'not_registered_pre_cpp_failure')
    status=pointer.get('status',{});process=status.get('process_evidence',{})
    need(pointer.get('attempt_relative')=='NativeChecks/'+attempt and status.get('role')=='native'and
        status.get('complete')is False and status.get('native_checks_passed')is False and
        status.get('process_closure')=='not_started'and
        process==dict(execution='not_started',validity='not_assessed',runtime_provenance='not_started',cooperative_capture='not_started'),
        'native_may_have_started')
    need(dispatch.get('finished')is True and dispatch.get('complete')is True and
        dispatch.get('condition_id')==case_id and dispatch.get('attempt_id')==attempt and
        dispatch.get('root_commit')==ORIGINAL_ROOT and dispatch.get('native_process_closure_verified')is True and
        dispatch.get('native_checks_passed')is False and dispatch.get('status')=='closed_native_failure','dispatch_not_closed')


def evidence(c,root):
    need(root!=ORIGINAL_ROOT,'original_source_cannot_be_resumed')
    source=private(c.source).resolve(strict=True);data=private(c.data).resolve(strict=True)
    registration=source/REGISTRATION;raw=registration.read_bytes().replace(b'\r\n',b'\n')
    need(h.sha(raw)==REGISTRATION_SHA256,'unpublished_or_changed_registration')
    value=json.loads(raw);ids=matrix.declaration()['groups'][0]['condition_ids']
    need(value.get('kind')=='axone_main_p6_prestart_failure_readback'and value.get('complete')is True and
        value.get('root_commit')==ORIGINAL_ROOT and value.get('conditions')==10 and
        value.get('native_processes_started')==0 and value.get('claims_released')is False and value.get('claims_changed')is False and
        [r['case_id']for r in value['cases']]==ids,'finite_registration_scope')
    selected=c.config['id'];rows=[r for r in value['cases']if r['case_id']==selected]
    need(len(rows)==1,'case_not_registered');row=rows[0];attempt=row['attempt_id']
    key,identity=claims.primary_identity(selected,c.config['training_binding'])
    original=CLAIMS/key/'claim.json';folder=data/'NativeChecks'/attempt
    expected=dict(failed_native_result=folder/'result.json',failed_native_pointer=data/'Seals'/attempt/'pointer.archive.json',
        original_primary_claim=original,dispatch=data/'Experiments'/('dispatch-'+attempt)/'state.json')
    for name,path in expected.items():
        need(record(private(path).resolve(strict=True))==row[name],'registered_evidence_changed:'+name)
    group_path=data/'Experiments/main-eval-native-0e7b1271-g00-01'
    for name,path in (('group_result',group_path/'result.json'),('group_run',group_path/'group-run.json')):
        need(record(private(path).resolve(strict=True))==value[name],'registered_group_changed')
    need(not(folder/'native-gate').exists()and not(folder/'gate-specification.json').exists(),'native_artifacts_exist')
    with redirect_stdout(io.StringIO()):
        c.seal.verify(SimpleNamespace(data_root=data,archive_id=h.ARCHIVE,verify_pointer=expected['failed_native_pointer'],
            maximum_bytes=64*1024**3,maximum_files=1000000))
    pointer=h.read(expected['failed_native_pointer'])
    need(pointer['manifest']['sha256']==row['manifest_sha256'],'original_manifest_changed')
    original_metadata(selected,attempt,key,identity,h.read(value['group_result']['path']),h.read(value['group_run']['path']),
        h.read(original),h.read(folder/'result.json'),pointer,h.read(expected['dispatch']))
    need(h.read(folder/'main-condition.json')==c.config,'scientific_condition_changed')
    # A new controller declaration must not change the compiled model or tests.
    previous=h.read(folder/'source-protocol.json')
    compared=0
    for r in previous['source_records']:
        name=r['workspace_path']
        if name.endswith(('.cpp','.h','.inc'))or name.endswith('CMakeLists.txt'):
            payload=(source/name).read_bytes().replace(b'\r\n',b'\n')
            need(len(payload)==r['canonical_lf_bytes']and h.sha(payload)==r['canonical_lf_sha256'],'cpp_changed:'+name)
            compared+=1
    need(compared>=25,'cpp_scope_incomplete')
    return original,dict(kind='axone_main_p6_first_cpp_execution_claim',schema_version=1,
        root_commit_at_dispatch=root,attempt_id=c.attempt,claim_key=key,primary_identity=identity,
        original_primary_claim=record(original),registration_canonical_lf_sha256=REGISTRATION_SHA256,
        original_failed_native_pointer=row['failed_native_pointer'],compiled_records_compared=compared,
        original_claim_released=False,original_failure_promoted=False,native_replay_authorized=False)


def available(c,root):
    original,_=evidence(c,root)
    need(not(original.parent/RECEIPT).exists(),'already_reserved_no_retry')
    return True


def acquire(c,root):
    key,_=claims.primary_identity(c.config['id'],c.config['training_binding'])
    if not(CLAIMS/key).exists():return claims.acquire(CLAIMS,c.config['id'],c.config['training_binding'],root,c.attempt)
    original,value=evidence(c,root);path=original.parent/RECEIPT
    # Existing permanent claim is retained. The one additional receipt is also
    # permanent if a later metadata write, controller or Native fails.
    with path.open('xb')as stream:
        stream.write((json.dumps(value,sort_keys=True,indent=2)+'\n').encode());stream.flush();os.fsync(stream.fileno())
    return path


def existing(c,root):
    key,_=claims.primary_identity(c.config['id'],c.config['training_binding'])
    original=CLAIMS/key/'claim.json';old=h.read(original)
    if old.get('root_commit_at_dispatch')==root:
        return claims.existing(CLAIMS,c.config['id'],c.config['training_binding'],root,c.attempt)
    original,value=evidence(c,root);path=private(original.parent/RECEIPT).resolve(strict=True)
    need(h.read(path)==value,'not_the_same_first_execution')
    return path
