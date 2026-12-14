"""Construct the real full catalogue only after original319 naturally closes.

Pure compose() is not admission. collect() reads actual controls before any
parent and after all metadata, never runs a model and never retries Native.
The caller still seals and verifies the output before handing it to P7.
"""
import copy
import re

import accounted_parent_catalog as catalogue
import accounted_parent_collection as collection


def need(value,reason):
    if not value:raise ValueError('accounted_parent_finalization_'+reason)


def compose(progress,documents,controls,producer_root,reader_sha256):
    """Pure document preparation, including explicitly synthetic unit fixtures."""
    catalogue.terminal_queue(documents['queue'],documents['owner'],documents['plan'])
    need(type(controls) is dict and set(controls)==set(catalogue.CONTROL_PATHS),'all_six_controls')
    need(type(producer_root) is str and re.fullmatch('[0-9a-f]{40}',producer_root) and
         type(reader_sha256) is str and re.fullmatch('[0-9a-f]{64}',reader_sha256),'published_producer_identity')
    need(progress.get('kind')=='axone_accounted_parent_inventory_progress' and
         progress.get('analysis_complete') is True and progress.get('required_parent_count')==310 and
         type(progress.get('ready_parent_count')) is int and progress['ready_parent_count']==310 and
         progress.get('pending_parent_ids')==[] and progress.get('observed_main_queue_finished') is True,
         'all310_actual_metadata_required')
    need(progress.get('all_parent_models_accounted') is False and all(progress.get(k) is False for k in (
        'p6_full_numeric_completion','p7_matrix_admitted','p7_computations_executed','models_executed_by_reader',
        'training_repeated','scientific_matrix_complete')),'unpromoted_source_progress')
    value=catalogue.catalogue(progress['parents'])
    value.update(reader_producer_root=producer_root,reader_canonical_lf_sha256=reader_sha256,
        control_records=copy.deepcopy(controls),selected_parent_still_requires_full_archive_verification=True,
        terminal_execution_accounted=True,global_P7_dispatch_admitted=False)
    return value


def collect(collector,controls,local_closeout,producer_root,reader_sha256):
    """Fail before collector access for a live, partial or substituted authority."""
    before=catalogue.read_controls(controls)
    progress=collection.collect_ready(collector,before['queue'],local_closeout)
    after=catalogue.read_controls(controls)
    need(after==before,'closed_controls_changed_during_collection')
    return compose(progress,after,controls,producer_root,reader_sha256)
