"""Recover original Branch/Ns Train sources from the retained Windows container.

The recognition models stay separate. Original schema2 objects are retained
as exact schema3 study objects before this job; no old Data2 path is assumed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys


def write(path, value):
    with path.open('x') as stream:json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    base = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work'); host = Path('/media/user/Data/TimeLearnerRefactor')
    assert q['kind'] == 'dendr_timelearner2_branch_ns_original_restore' and q['schema_version'] == 1
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = base/'sdk/historical-python-support-20261207-a1'; sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store, resolve, materialize
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.physical_data_projection import project_physical_model_data
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    primary = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    context = ArchiveContext(primary, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    catalogue = load(resolve(q['catalogue'], context))
    require(catalogue['kind'] == 'timelearner_closed_windows_recognition_full_primary' and
        catalogue['members'] == 3895 and catalogue['expanded_bytes'] == 3052152073 and
        catalogue['retained_native_group_closure_rechecked'] and catalogue['source_statuses_preserved'] and
        catalogue['sources_deleted'] == 0, 'branch_ns_wrong_complete_source_catalogue')
    independent = load(resolve(q['accepted_independent_reader'], context))
    require(independent['kind'] == 'timelearner_Branch_Ns_Cpair_independent48_gallery96' and
        independent['restored_members'] == 3895 and independent['complete_observations'] == 48 and
        independent['two_complete_stable_cache_readbacks'] and
        independent['source_catalogue']['sha256'] == q['catalogue']['sha256'] and
        independent['source_catalogue']['size'] == q['catalogue']['bytes'] and
        independent['original_Train_outcome'] == {row['profile_id']:row['source_training_outcome']
            for row in catalogue['source_cases']}, 'branch_ns_later_independent_reader_source_join')
    for key, original in [('bundle','bundle.json'),('primary','primary.tar.xz')]:
        require(all(q[key][field] == catalogue['objects'][original][field] for field in ('sha256','bytes')),
                'branch_ns_original_wire_changed')
    output = base/'readbacks'/q['job_id']; cache = base/'historical-input-cache'/q['job_id']
    assert not output.exists() and not cache.exists(); cache.parent.mkdir(exist_ok=True)
    assert shutil.disk_usage(base).free >= 72*1024**3 and shutil.disk_usage(primary).free >= (64*1024**3+512*1024**2)
    output.mkdir(); before = source_closure(sdk)
    registry = Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3'); lease = disk = None
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (output, 'write'), (cache, 'write'))], ttl_seconds=7200,
            demands=dict(slots=1, memory_bytes=12*1024**3, disk_bytes=8*1024**3))
        published = primary/'runs'/q['job_id']
        disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access='write') for p in
            (primary/'objects', published)], ttl_seconds=7200, demands=dict(disk_bytes=512*1024**2))
        write(output/'reservations.json', dict(worker=lease, primary=disk))
        package = cache/'package'; package.mkdir(parents=True)
        for key, name in [('bundle','bundle.json'),('primary','primary.tar.xz'),('catalogue','original-typed-catalogue.json')]:
            materialize(q[key], package/name, context)
        bundle = load(package/'bundle.json')
        require(bundle['schema_version'] == 2 and len(bundle['members']) == 3895 and
            bundle['expanded_bytes'] == 3052152073, 'branch_ns_source_inventory_changed')
        receipt = restore_native_bundle(package/'bundle.json', cache/'source', compatibility=RETAIN_ALIASES)
        audit_root = cache/'source/full-Train-audit'; accepted = load(audit_root/'terminal.json')
        require(accepted['execution'] == 'completed' and accepted['all_analysis_children_closed'] and
            accepted['new_Native_calls'] == 0 and accepted['source_Train_outcomes_unchanged'] and
            {row['profile'] for row in accepted['cases']} == {'asymrm_c1nf','tau_h0_cquarter'},
            'branch_ns_original_full_audit_not_closed')
        write(output/'accepted-original-audit.json', accepted)
        physical_cases = {}; (cache/'physical').mkdir()
        for profile in ('asymrm_c1nf','tau_h0_cquarter'):
            relative = 'source-cold-pair/'+profile+'/train/native/train_stopped_state.json'
            source = cache/'source'/relative; original = file_record(source); bound = bundle['members'][relative]
            require((original['size'],original['sha256']) == (bound['bytes'],bound['sha256']), 'branch_ns_original_Train_changed')
            # The complete accepted historical audit is retained alongside the
            # original source. This new projection grants no training proof.
            case_audit = load(audit_root/profile/'terminal.json')
            accepted_case = next(row for row in accepted['cases'] if row['profile'] == profile)
            require(case_audit == {k:v for k,v in accepted_case.items() if k != 'profile'} and
                case_audit['execution'] == 'completed' and case_audit['full_DATA_audit_passed'] is True and
                case_audit['source_outcome'] == next(row for row in catalogue['source_cases'] if
                    row['profile_id'] == profile)['source_training_outcome'], 'branch_ns_original_case_audit_not_accepted')
            for record_key, relative_file in [('audit','full-Train-audit/'+profile+'/full-primary-audit.json'),
                    ('source_job','source-cold-pair/'+profile+'/train/native/job.json'),
                    ('native_execution','source-cold-pair/'+profile+'/train/native/execution.json')]:
                observed = file_record(cache/'source'/relative_file)
                bound_audit = case_audit[record_key]
                require((observed['size'],observed['sha256']) == (bound_audit['size'],bound_audit['sha256']),
                    'branch_ns_original_full_audit_source_join:'+record_key)
            write(output/(profile+'-accepted-original-audit.json'), case_audit)
            source_document = load(source)
            require(source_document['kind'] == 'timelearner_stopped_state' and
                source_document['training_outcome'] == next(r for r in catalogue['source_cases'] if
                    r['profile_id'] == profile)['source_training_outcome'], 'branch_ns_training_source_role_or_status')
            data = project_physical_model_data(source_document)
            path = cache/'physical'/(profile+'-actual-solo-DATA.json'); write(path, data)
            require(path.stat().st_size <= 128*1024**2, 'branch_ns_physical_projection_ceiling')
            reference = store(path, context)
            physical_cases[profile] = dict(file=file_record(path), reference=reference,
                source_boundary=data['source_boundary'], configuration=data['configuration'],
                original_source=original, original_recorded_source_root=catalogue['source_roots']['source-cold-pair'],
                captured_per_input=data['neuron']['metadata']['training']['captured_per_input'],
                accepted_original_case_audit=file_record(audit_root/profile/'terminal.json'))
            del source_document, data
            registry.heartbeat(lease['token'], ttl_seconds=7200); volume.heartbeat(disk['token'], ttl_seconds=7200)
        require(source_closure(sdk) == before, 'branch_ns_reader_source_changed')
        result = dict(kind='dendr_timelearner2_historical_restore_result', schema_version=1,
            execution='completed', validity='valid', catalogue=q['catalogue'], bundle=q['bundle'], primary=q['primary'],
            restoration=receipt, physical_cases=physical_cases, original_source_files_deleted=0,
            new_native_model_calls=0, scientific_trains=0, source_evidence_reaudit_complete=False,
            original_accepted_audit_retained=file_record(audit_root/'terminal.json'),
            accepted_later_independent_reader=q['accepted_independent_reader'],
            original_catalogue_reader_pending_flag_preserved=catalogue['independent_primary_reader_complete'],
            recognition_model_used_as_Train=False, original_Train_sources_extracted_directly=True,
            original_working_cache=str(cache), scientific_verdict=None)
        write(output/'result.json', result); reference = store(output/'result.json', context)
        published.mkdir(); write_json_record(published/'restoration.json.archive.json', reference, output_root=published)
        write(output/'terminal.json', dict(execution='completed', validity='valid', reference=reference, scientific_trains=0))
    finally:
        if disk:volume.release(disk['token'], note='Original Windows Train sources retained with full lossless container')
        if lease:registry.release(lease['token'], note='Full Branch Ns source restore and exact physical projections closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
