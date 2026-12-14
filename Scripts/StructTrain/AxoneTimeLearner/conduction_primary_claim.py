"""Permanent primary identities for P1 conditions and actual implementation trees."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re

def need(v,r):
    if not v:raise ValueError(r)

def identity(condition,library_trees,cpp_sha256):
    need(condition.get('kind')=='axone_conduction_operating_envelope_condition' and
        type(condition.get('cold_repeat_index')) is int and 0<=condition['cold_repeat_index']<3 and
        condition.get('id')==condition.get('cold_repeat_group','')+'_r'+str(condition['cold_repeat_index']),
        'conduction_claim_condition')
    need(set(library_trees)=={'Libraries/Nmsdk-PulseLib','Rdk'} and
        all(type(v) is str and re.fullmatch('[0-9a-f]{40}',v) for v in library_trees.values()) and
        type(cpp_sha256) is str and re.fullmatch('[0-9a-f]{64}',cpp_sha256),'conduction_claim_implementation')
    science=deepcopy(condition)
    # These are source pointers/status declarations, not the experimental
    # factors. The full parameter-profile record remains in the identity;
    # changing that profile is an explicit new primary condition.
    for k in ('historical_source_record','actual_native_execution_performed','scientific_result'):
        science.pop(k,None)
    value=dict(protocol_id='P1-operating-envelope-runtime-v1',condition=science,
        production_library_trees=dict(library_trees),producer_cpp_sha256=cpp_sha256)
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest(),value

def dispatch(root,attempt):
    need(type(root) is str and re.fullmatch('[0-9a-f]{40}',root) and
        type(attempt) is str and re.fullmatch('[a-z][a-z0-9-]{1,95}',attempt),'conduction_claim_dispatch')

def registry(directory):
    directory=Path(directory)
    for item in (directory,*directory.absolute().parents):
        need(not item.is_symlink() and not item.is_junction(),'conduction_claim_reparse')
    return directory.resolve(strict=True)

def acquire(directory,condition,trees,cpp_sha256,root,attempt):
    key,value=identity(condition,trees,cpp_sha256);dispatch(root,attempt);directory=registry(directory)
    path=directory/key
    try:path.mkdir()
    except FileExistsError as error:raise ValueError('conduction_primary_already_claimed_no_retry') from error
    row=dict(kind='axone_conduction_primary_claim',schema_version=1,claim_key=key,primary_identity=value,
        root_commit_at_dispatch=root,attempt_id=attempt,owner_pid_at_claim=os.getpid(),
        metadata_change_releases_claim=False,expiry_releases_claim=False)
    with (path/'claim.json').open('xb') as f:
        f.write((json.dumps(row,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode());f.flush();os.fsync(f.fileno())
    return path/'claim.json'

def existing(directory,condition,trees,cpp_sha256,root,attempt):
    key,value=identity(condition,trees,cpp_sha256);dispatch(root,attempt);directory=registry(directory)
    for p in (directory/key,directory/key/'claim.json'):
        need(not p.is_symlink() and not p.is_junction(),'conduction_claim_reparse')
    path=directory/key/'claim.json';row=json.loads(path.read_bytes())
    need(row.get('kind')=='axone_conduction_primary_claim' and type(row.get('schema_version')) is int and row['schema_version']==1 and
        row.get('claim_key')==key and row.get('primary_identity')==value and row.get('root_commit_at_dispatch')==root and
        row.get('attempt_id')==attempt and type(row.get('owner_pid_at_claim')) is int and row['owner_pid_at_claim']>0 and
        row.get('metadata_change_releases_claim') is False and row.get('expiry_releases_claim') is False,'conduction_claim_changed')
    return path
