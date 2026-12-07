"""Verify a closed payload without relabelling its failed original producer."""
import hashlib
from pathlib import Path
import re
import zipfile
import portable_readiness21 as portable


def need(value,reason):
    if not value:raise ValueError('portable_closed_bundle_'+reason)


def record(path):
    path=Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size,sha256=hashlib.file_digest(stream,'sha256').hexdigest())


def file_record(row):
    need(type(row) is dict and set(row)=={'bytes','sha256'} and type(row['bytes']) is int
         and row['bytes']>0 and re.fullmatch('[0-9a-f]{64}',row['sha256']) is not None,'file_record')


def verify_zip(path,files,*,maximum_bytes=2*1024**3,maximum_members=150000,progress=None):
    need(type(files) is dict and 0<len(files)<=maximum_members,'member_count')
    seen=set();total=0
    for name,row in files.items():
        portable.member(name)
        need(name.casefold() not in seen,'case_alias');seen.add(name.casefold())
        need(type(row) is dict and set(row)=={'bytes','sha256'} and type(row['bytes']) is int
             and row['bytes']>=0 and re.fullmatch('[0-9a-f]{64}',row['sha256']) is not None,'member_record')
        total+=row['bytes']
    need(total<=maximum_bytes,'uncompressed_budget')
    before=record(path);need(before['bytes']<=maximum_bytes,'archive_budget')
    completed=0
    with zipfile.ZipFile(path) as archive:
        infos=archive.infolist();names=[info.filename for info in infos]
        need(len(names)==len(set(names))==len(files) and set(names)==set(files),'exact_member_namespace')
        for ordinal,info in enumerate(infos):
            expected=files[info.filename]
            need(not info.is_dir() and not info.flag_bits&1 and info.file_size==expected['bytes'],'member_header')
            digest=hashlib.sha256();size=0
            with archive.open(info) as stream:
                while block:=stream.read(1024**2):
                    size+=len(block);need(size<=expected['bytes'],'member_expansion_budget');digest.update(block)
            need(dict(bytes=size,sha256=digest.hexdigest())==expected,'member_sha256:'+info.filename)
            completed+=size
            if progress:progress(dict(members=ordinal+1,expected_members=len(files),uncompressed_bytes=completed))
    need(record(path)==before,'archive_changed_during_verification')
    return dict(archive_record=before,members=len(files),uncompressed_bytes=completed,
                all_member_sha256_verified=True,all_crc_reads_completed=True)


def recovered_index(contents,contents_record,package_record,*,writer_root,original_owner,forensic_proof):
    """Schema2 explicitly separates the new index writer from the old payload."""
    portable.validate(contents)
    need(type(writer_root) is str and re.fullmatch('[0-9a-f]{40}',writer_root) is not None
         and writer_root!=contents['producer_root'],'distinct_index_writer')
    for row in (contents_record,package_record):file_record(row)
    for row in (original_owner,forensic_proof):
        need(type(row) is dict and set(row)=={'path','bytes','sha256'} and type(row['path']) is str
             and row['path'],'evidence_reference')
        file_record({k:row[k] for k in ('bytes','sha256')})
    return dict(kind='axone_portable_readiness21_bundle_index',schema_version=2,
        producer_root=writer_root,payload_producer_root=contents['producer_root'],compiled_root=contents['compiled_root'],
        contents=dict(name='contents.json',**contents_record),package=dict(name='readiness21.zip',**package_record),
        member_count=len(contents['files']),uncompressed_bytes=contents['total_bytes'],
        runtime_file_count=contents['runtime_file_count'],models_executed=False,runtime_execution_allowed=False,
        native21_started=False,full_P8_accepted=False,
        recovery=dict(kind='independent_closed_payload_verification',original_preparation_owner=original_owner,
            original_preparation_complete=False,original_namespace_assertion_passed=False,
            retained_full_hash_proof=forensic_proof,original_failure_reclassified=False))


def namespace_delta(before,after):
    """Keep the failing paths/stat signatures instead of losing another snapshot."""
    return dict(added=sorted(set(after)-set(before)),missing=sorted(set(before)-set(after)),
        changed=[dict(path=name,before=before[name],after=after[name])
                 for name in sorted(set(before)&set(after)) if before[name]!=after[name]])
