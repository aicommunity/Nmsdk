"""Bound the terminal catalogue publication to its genuinely closed reader.

No simulation, process termination or Native retry is provided here.
Document constructors are pure; the publisher supplies verified file records.
"""
import copy
import json
from pathlib import Path
import re

import accounted_parent_catalog as catalogue


def need(value,reason):
    if not value:raise ValueError('accounted_parent_publication_'+reason)


def natural(job):
    return job.get('kind')=='axone_windows_owned_worker_result' and type(job.get('schema_version')) is int and job['schema_version']==1 and \
        job.get('ownership_scope')=='bound_windows_worker_job' and job.get('execution')=='completed' and \
        job.get('validity')=='valid' and type(job.get('returncode')) is int and job['returncode']==0 and \
        job.get('all_processes_closed') is True and job.get('descendants_terminated') is False


def file_record(value):
    need(type(value) is dict and set(value)=={'bytes','sha256'} and type(value['bytes']) is int and
        0<value['bytes']<=1024**2 and type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}',value['sha256']),
        'bounded_file_record')


def reference(value,pointer):
    catalogue.inventory(value)
    result=dict(kind=catalogue.REFERENCE,schema_version=1,parent_count=310,complete_numeric_parent_count=300,
        partial_numeric_parent_count=10,p6_full_numeric_completion=False,original_runtime_uncertainty_preserved=True,
        reader_producer_root=value['reader_producer_root'],pointer=copy.deepcopy(pointer))
    catalogue.reference_contract(result);return result


def small_json(path):
    path=Path(path);need(0<path.stat().st_size<=1024**2,'small_metadata_only')
    return json.loads(path.read_bytes())


def open_original(windows,kernel,pid,creation):
    """Return a retained query/synchronize handle, never a terminate handle."""
    import ctypes
    open_process=kernel.OpenProcess
    open_process.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    open_process.restype=ctypes.c_void_p
    handle=open_process(0x1000|0x100000,False,pid)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    try:
        identity=windows.identity(handle)
        need(identity['creation_filetime']==creation,'original_authority_creation')
    except BaseException:
        windows.close(handle);raise
    return handle,dict(pid=pid,**identity)


def publication(reference,reference_record,owner,owner_record,proof,proof_record,settlement):
    """Pure final marker; files must already exist and match these records."""
    catalogue.reference_contract(reference)
    for record in (reference_record,owner_record,proof_record):file_record(record)
    need(owner.get('kind')=='axone_accounted_parent_publication_owner' and owner.get('finished') is True and
        owner.get('complete') is True and natural(owner['owned_job']),'natural_closed_collector_required')
    need(owner.get('producer_root')==proof.get('producer_root')==reference['reader_producer_root'] and
        owner.get('worker_verification')==proof_record and proof.get('complete') is True and proof.get('finished') is True and
        proof.get('draft_reference_record')==reference_record and proof.get('parent_count')==310 and
        proof.get('complete_numeric_parent_count')==300 and proof.get('partial_numeric_parent_count')==10,
        'same_real_collector_and_reference')
    need(all(proof.get(key) is False for key in ('models_executed','compiler_executed','training_repeated',
        'p6_full_numeric_completion','scientific_matrix_complete','p7_computations_executed')) and
        proof.get('selected_parent_still_requires_full_archive_verification') is True and
        proof.get('global_parent_catalog_admitted') is True,'metadata_only_not_scientific_promotion')
    need(settlement.get('exceeded_reservation') is False and settlement.get('over_capacity') is False and
        settlement.get('native_execution_attested') is False,'closed_analysis_capacity_required')
    return dict(kind='axone_accounted_parent_catalog_publication',schema_version=1,complete=True,
        reference=copy.deepcopy(reference),reference_record=copy.deepcopy(reference_record),
        owner_record=copy.deepcopy(owner_record),worker_verification=copy.deepcopy(proof_record),
        capacity_settlement=copy.deepcopy(settlement),all310_parent_models_accounted=True,
        global_parent_catalog_admitted=True,p6_full_numeric_completion=False,scientific_matrix_complete=False,
        models_executed_by_publisher=False,training_repeated=False,p7_computations_executed=False,
        selected_parent_still_requires_full_archive_verification=True,publication_is_not_scientific_P7_admission=True)
