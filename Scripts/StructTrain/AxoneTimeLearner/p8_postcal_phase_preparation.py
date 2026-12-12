"""Prepare Test packets from independently accepted immutable Train/Cal parents.

No model execution, new training, threshold selection or runtime admission.
Published scope pins the reader proof and closed owner; the primary files are
checked against the exact manifest referenced by that proof. A later scientific
runner still needs its own archive contract, runtime, capacity and first claim.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath

import p8_native_evaluation_request as request


def need(condition, reason):
    if not condition: raise ValueError('p8_postcal_prepare_'+reason)


def record(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'ordinary_file')
    need(path.stat().st_size<=8*1024**3,'bounded_file')
    sha=hashlib.sha256();size=0
    with path.open('rb') as stream:
        while chunk:=stream.read(1024**2):size+=len(chunk);sha.update(chunk)
    return dict(bytes=size,sha256=sha.hexdigest())


def checked(path, expected):
    need(record(path)=={k:expected[k] for k in ('bytes','sha256')},'exact_file_'+Path(path).name)
    return Path(path)


def read(path):
    need(Path(path).stat().st_size<=1024**2,'bounded_json')
    return request.strict(Path(path).read_bytes())


def child(root, relative):
    need(type(relative) is str and '\\' not in relative and ':' not in relative,'relative_path')
    parts=PurePosixPath(relative)
    need(not parts.is_absolute() and all(p not in ('..','.') for p in parts.parts),'contained_relative')
    result=Path(root).joinpath(*parts.parts)
    need(result.resolve().is_relative_to(Path(root).resolve()),'contained_resolved')
    return result


def prepare(scope, data_root, input_root, *, validate_reader_execution=None):
    """Return exact packet plus non-admitting provenance, retaining negative Cal."""
    data_root=Path(data_root);input_root=Path(input_root)
    review=child(data_root,scope['review_relative'])
    proof=read(checked(review/'verification.json',scope['reader_proof']))
    owner_path=(child(data_root,scope['reader_owner_relative']) if 'reader_owner_relative' in scope
                else review/'owner.json')
    owner=read(checked(owner_path,scope['reader_owner']))
    need(owner['execution']=='completed' and owner['validity']=='valid' and owner['returncode']==0 and
        owner['all_processes_closed'] is True and owner['descendants_terminated'] is False,'natural_reader_closure')
    need(proof['producer_root']==scope['reader_root'] and proof['complete'] is proof['finished'] is
        proof['whole_TrainCal_semantics_read'] is proof['quantity_settled'] is True,'accepted_whole_TrainCal')
    if validate_reader_execution is None:
        need(proof['models_executed'] is proof['Native_executed'] is proof['TrainCalTest_replayed'] is False,
            'independent_reader_not_reexecution')
    else:
        # Alternate reader schemas require an explicit caller-supplied audit
        # of the pinned execution contract. Never infer absent flags or add
        # invented fields to an existing scientific receipt.
        need(validate_reader_execution(proof,scope) is True,'explicit_reader_execution_contract')
    checked(Path(proof['actual_reading']['path']),proof['actual_reading'])
    pointer_path=child(data_root,scope['pointer_relative'])
    need(Path(proof['pointer']['path']).resolve()==pointer_path.resolve(),'bound_pointer_path')
    pointer=read(checked(pointer_path,proof['pointer']))
    need(pointer['archive_id']==scope['archive_id'] and pointer['volume_serial']==scope['volume_serial'] and
        pointer['attempt_relative']==scope['attempt_relative'] and pointer['status']['positive_closed_Native_evidence_complete'] is True,
        'bound_closed_primary')
    manifest_path=child(data_root,pointer['manifest_relative'])
    manifest=read(checked(manifest_path,pointer['manifest']))
    need(manifest['archive_id']==scope['archive_id'] and manifest['attempt_relative']==scope['attempt_relative'] and
        manifest['file_count']==pointer['file_count']==len(manifest['files']),'bound_inventory')
    primary=child(data_root,scope['attempt_relative']);total=0
    for relative,expected in manifest['files'].items():
        checked(child(primary,relative),expected);total+=expected['bytes']
    need(total==manifest['total_bytes']==pointer['total_bytes'],'entire_pinned_inventory_bytes')
    def sealed(relative):
        need(relative in manifest['files'],'frozen_file_in_accepted_manifest')
        return checked(child(primary,relative),manifest['files'][relative])
    condition=read(sealed('inputs/runtime-case.json'))
    need(condition['id']==scope['case_id'] and condition['factors']['span_ms']==scope['span_ms'],'same_original_condition')
    files={name:sealed('native-gate/native/P8ScientificTrainCal/'+name) for name in
        ('export-manifest.json','evaluation-freeze.json','frozen-archive.json.zlib','frozen-calibration-report.json.zlib')}
    freeze=read(files['evaluation-freeze.json'])
    need(freeze['run_id']==condition['id'] and freeze['source_evaluation_record']==condition['source_evaluation_record'],
        'same_postcal_freeze')
    cal=proof['calibration'];outcomes={row['receiver_id']:row for row in cal['recipient_outcomes']}
    need(cal['complete'] is True and freeze['tree_sha256']==cal['tree_sha256'],'independently_read_tree')
    need(len(freeze['recipients'])==len(outcomes)==cal['receivers'],'entire_frozen_roster')
    for row in freeze['recipients']:
        rid=row['receiver_id'];expected=cal['final_receiver_fingerprints'][rid]
        need(row['model_sha256']==expected['model_sha256'] and row['threshold']==expected['threshold']==outcomes[rid]['threshold'] and
            row['calibration_state']==outcomes[rid]['state'],'unchanged_accepted_Cal_including_negative')
    def input_bytes(key):
        row=condition['input_records'][key]
        return checked(child(input_root,row['workspace_path']),row).read_bytes()
    packet,summary=request.build_phase_packet(input_bytes('evaluation'),input_bytes('panel'),input_bytes('corpus'),
        files['evaluation-freeze.json'].read_bytes())
    return packet,dict(summary,case_id=condition['id'],span_ms=scope['span_ms'],reader_proof=scope['reader_proof'],
        original_primary=str(primary),pointer=proof['pointer'],accepted_Cal_outcomes=cal['recipient_outcomes'],
        entire_pinned_inventory_files=len(manifest['files']),entire_pinned_inventory_bytes=total,
        frozen_inputs={name:dict(path=str(path),**record(path)) for name,path in files.items()},
        scientific_evaluation_executed=False,new_claims_created=False,new_reservations_created=False,
        full_P8_accepted=False,archive_contract_revalidation_still_required=True)
