"""Permanent primary P4 claim; a source-only commit cannot repeat training."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import re

def need(value,reason):
    if not value:raise ValueError(reason)

def identity(condition,reference_sha256):
    need(type(condition) is dict and type(condition.get('id')) is str and
        re.fullmatch('[a-z0-9_]{1,160}',condition['id']) and re.fullmatch('[0-9a-f]{64}',reference_sha256),
        'main_primary_condition_identity')
    value={'protocol_id':'P4-main-axone-training-v3','condition':condition,'receiver_reference_sha256':reference_sha256}
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest(),value

def acquire(directory,condition,reference_sha256,root_commit,attempt_id):
    key,value=identity(condition,reference_sha256);directory=Path(directory).resolve(strict=True)
    need(directory.is_dir() and not directory.is_symlink() and not directory.is_junction(),'main_primary_claim_directory')
    need(re.fullmatch('[0-9a-f]{40}',root_commit) and re.fullmatch('[a-z0-9-]{1,95}',attempt_id),'main_primary_claim_dispatch_identity')
    path=directory/key
    try:path.mkdir()
    except FileExistsError as error:raise ValueError('main_primary_already_claimed_no_training_retry') from error
    document={'kind':'axone_main_primary_training_claim','schema_version':1,'claim_key':key,'identity':value,
        'root_commit_at_dispatch':root_commit,'attempt_id':attempt_id,'owner_pid_at_claim':os.getpid(),
        'expiry_releases_claim':False,'source_commit_change_releases_claim':False}
    with (path/'claim.json').open('xb') as stream:
        stream.write((json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode());stream.flush();os.fsync(stream.fileno())
    return path/'claim.json'

def existing(directory,condition,reference_sha256,attempt_id):
    key,value=identity(condition,reference_sha256);path=Path(directory).resolve(strict=True)/key/'claim.json'
    document=json.loads(path.read_bytes());need(document['claim_key']==key and document['identity']==value and
        document['attempt_id']==attempt_id,'main_primary_claim_not_the_same_attempt');return path
