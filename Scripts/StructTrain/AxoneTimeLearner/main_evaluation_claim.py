"""Permanent atomic dispatch claims for a real training outcome and P6/P8 case."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re

def need(value,reason):
    if not value:raise ValueError(reason)

def primary_identity(case_id,binding,protocol_id='P6-main-axone-evaluation-v3'):
    need(isinstance(case_id,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,160}',case_id) and
         isinstance(binding,dict) and binding.get('case_id')==case_id,'main_eval_claim_case_identity')
    manifest=binding['native_pointer']['manifest_sha256'];archive=binding['archive']['raw_sha256']
    if binding.get('provenance_kind')=='physical_reconstruction_v1':
        need(binding['recovery_evidence']['new_training'] is False and
            binding['recovery_evidence']['original_native_failure_promoted'] is False,'main_eval_claim_recovery_is_not_training')
        manifest=binding['recovery_evidence']['original_native_pointer']['manifest_sha256']
    need(all(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value) for value in (manifest,archive)),
         'main_eval_claim_parent_identity')
    need(protocol_id in ('P6-main-axone-evaluation-v3','P6-all-spans-local-m4-evaluation-v1',
                        'P6-all-spans-local-m4-evaluation-v2',
                        'P6-all-spans-local-m4-evaluation-v3',
                        'P6-all-spans-local-m4-evaluation-v4',
                        'P6-all-spans-local-m4-evaluation-v5',
                        'P8-trained-arbor-transfer-v1'),'main_eval_claim_protocol')
    identity={'protocol_id':protocol_id,'condition_id':case_id,
              'training_native_manifest_sha256':manifest,'training_archive_raw_sha256':archive}
    raw=json.dumps(identity,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest(),identity

def acquire(directory,case_id,binding,root_commit,attempt_id,protocol_id='P6-main-axone-evaluation-v3'):
    key,identity=primary_identity(case_id,binding,protocol_id)
    need(re.fullmatch('[0-9a-f]{40}',root_commit) is not None and
         re.fullmatch('[a-z0-9-]{1,100}',attempt_id) is not None,'main_eval_claim_dispatch_identity')
    directory=Path(directory)
    need(not directory.is_symlink() and not directory.is_junction(),'main_eval_claim_registry')
    directory=directory.resolve(strict=True)
    need(directory.is_dir() and not directory.is_symlink() and not directory.is_junction(),'main_eval_claim_registry')
    path=directory/key
    try:path.mkdir()
    except FileExistsError as error:raise ValueError('main_eval_primary_already_claimed_no_retry') from error
    # The directory remains claimed if writing fails or the owner later dies.
    # No timeout or source-only commit can permit the same primary evaluation.
    record={'kind':'axone_main_evaluation_dispatch_claim','schema_version':1,'claim_key':key,
            'primary_identity':identity,'root_commit_at_dispatch':root_commit,'attempt_id':attempt_id,
            'owner_pid_at_claim':os.getpid(),'expiry_releases_claim':False,'metadata_change_releases_claim':False}
    with (path/'claim.json').open('xb') as stream:
        stream.write((json.dumps(record,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())
        stream.flush();os.fsync(stream.fileno())
    return path/'claim.json'


def existing(directory,case_id,binding,root_commit,attempt_id,protocol_id='P6-main-axone-evaluation-v3'):
    """Verify an existing permanent claim without acquiring or releasing it."""
    key,identity=primary_identity(case_id,binding,protocol_id)
    need(re.fullmatch('[0-9a-f]{40}',root_commit) is not None and
         re.fullmatch('[a-z0-9-]{1,100}',attempt_id) is not None,'main_eval_claim_dispatch_identity')
    directory=Path(directory)
    for path in (directory,directory/key,directory/key/'claim.json'):
        need(not path.is_symlink() and not path.is_junction(),'main_eval_claim_registry')
    directory=directory.resolve(strict=True);path=directory/key/'claim.json'
    need(directory.is_dir() and path.is_file(),'main_eval_claim_registry')
    value=json.loads(path.read_bytes())
    need(value.get('kind')=='axone_main_evaluation_dispatch_claim' and
         type(value.get('schema_version')) is int and value['schema_version']==1 and
         value.get('claim_key')==key and value.get('primary_identity')==identity and
         value.get('root_commit_at_dispatch')==root_commit and value.get('attempt_id')==attempt_id and
         type(value.get('owner_pid_at_claim')) is int and value['owner_pid_at_claim']>0 and
         value.get('expiry_releases_claim') is False and value.get('metadata_change_releases_claim') is False,
         'main_eval_claim_not_the_same_attempt')
    return path
