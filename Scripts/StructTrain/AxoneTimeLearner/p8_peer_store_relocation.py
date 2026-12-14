"""Audit relocated Windows Store reports without editing their original JSON.

Caller independently binds origin/destination to closed transport and seal.
This function checks all declarations/files/accounting, not process ownership.
"""
from pathlib import Path, PureWindowsPath

from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import files,load
from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import integer,regular


def need(condition,reason):
    if not condition:raise ValueError('p8_peer_store_relocation_'+reason)


def audit_relocated_store(root,report,expected_windows,*,original_root):
    root=Path(root);regular(root,directory=True)
    need(type(original_root) is str and type(report.get('root')) is str,'explicit_original_root')
    origin=PureWindowsPath(original_root);reported=PureWindowsPath(report['root'])
    need(origin.is_absolute() and reported.is_absolute() and '..' not in origin.parts and '..' not in reported.parts and
        origin==reported and origin!=PureWindowsPath(str(root.resolve(strict=True))),'same_declared_original_root_and_distinct_destination')
    need(report['kind']=='axone_arbor_observation_store' and report['schema_version']==1 and report['faulted'] is False and
        report['compression']=='qt_qcompress_zlib_v1' and integer(report['stored_windows'],1024,1)==len(expected_windows) and
        report['in_memory_observation_history_retained'] is False and report['full_window_members_audited_on_each_primary_load'] is False and
        report['classification_evaluated'] is False and report['full_P8_accepted'] is False,'original_store_report_scope')
    declarations=report['declarations'];need(type(declarations) is list and len(declarations)==len(expected_windows),'all_declarations')
    expected_names={'store.json'};seen=set()
    for row in declarations:
        reference=row['window_reference']
        need(reference in expected_windows and reference not in seen and row['store_attempted'] is True and
            (row['phase'],row['ordinal'])==expected_windows[reference],'one_exact_window_binding')
        seen.add(reference);manifest=load(root/reference/'manifest.json')
        need(row['declaration']==manifest['declaration'],'declaration_equals_actual_manifest')
        expected_names.add(row['declaration']['file']);expected_names.add(reference)
    need({p.name for p in root.iterdir()}==expected_names,'entire_relocated_store_namespace')
    actual=files(root);total=sum(r['bytes'] for r in actual.values())
    need(integer(report['written_files'],50000,1)==len(actual) and integer(report['written_bytes'],32*1024**3,1)==total,
        'original_report_matches_every_relocated_file')
    return dict(complete=True,files=len(actual),bytes=total,original_report_root=report['root'],
        actual_store_root=str(root.resolve(strict=True)),explicit_relocation=True,original_report_rewritten=False,
        closed_transport_and_origin_binding_attested_by_this_function=False)
