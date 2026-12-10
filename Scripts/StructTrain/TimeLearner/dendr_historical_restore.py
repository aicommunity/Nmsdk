"""Restore the accepted Classic/Rs primary before any new historical probe.

The original production wire and typed catalogue are retained byte-for-byte in
the new study's CAS. No old path, object or running experiment is modified.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

BASE = Path('/home/user/dendr-timelearner2')
HOST = Path('/home/user/timelearner-refactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    global BASE, HOST
    worker4 = q['schema_version'] == 2
    m40 = q['schema_version'] == 3
    if worker4:
        BASE = Path('/home/user/dendr-timelearner2'); HOST = Path('/home/user/Nmsdk-experiments')
    elif m40:
        BASE = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work'); HOST = Path('/media/user/Data/TimeLearnerRefactor')
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_historical_restore' and q['schema_version'] in (1, 2, 3)
    if worker4:assert q['worker_host'] == 'Worker4'
    if m40:assert q['worker_host'] == 'M40'
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    sdk = BASE/'sdk'/('historical-python-support-20261207-a1' if worker4 or m40 else 'source-telemetry-sdk-20261207-a1')
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, materialize, store
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle, RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.physical_model_data_evidence import audit_physical_model_data
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    before = source_closure(sdk); catalogue = load(resolve(q['catalogue'], context))
    expected_kind = {1:'timelearner_M40_Classic_Rs_AsymRm_Cpair_full_primary',
        2:'timelearner_Worker4_Classic_Ns_AsymRm_Cpair_full_primary',
        3:'timelearner_Branch_Rs_AsymRm_C1_Cquarter_full_primary_audit'}[q['schema_version']]
    require(catalogue['kind'] == expected_kind and catalogue['new_native_model_calls'] == 0,
            'historical_restore_wrong_typed_catalogue')
    if m40:
        accepted = load(resolve(q['accepted_independent_audit'], context))
        record = accepted['source_catalogues']['Train']
        require(accepted['kind'] == 'timelearner_Branch_Rs_AsymRm_Cpair_independent_primary_and_48_gallery' and
            accepted['restored_members']['Train'] == catalogue['members'] == 2535 and
            record['sha256'] == q['catalogue']['sha256'] and record['size'] == q['catalogue']['bytes'] and
            catalogue['original_groups_reobserved_closed'] and catalogue['original_sources_retained'] and
            [(r['profile_id'],r['model_revision'],r['native_execution_counts']) for r in accepted['training']] ==
            [(r['profile_id'],r['model_revision'],r['native_execution_counts']) for r in catalogue['cases']],
            'historical_restore_accepted_branch_training_source_join')
    else:require(catalogue['full_native_Train_audit_passed'] is True, 'historical_restore_training_audit_missing')
    for key in ('bundle', 'primary'):
        require(all(q[key][k] == catalogue[key][k] for k in ('sha256', 'bytes', 'object')),
                'historical_restore_content_not_catalogued')
    output = BASE/'readbacks'/q['job_id']; restored = PRIMARY/'historical-input-cache'/q['job_id']
    published = PRIMARY/'runs'/q['job_id']; require(not output.exists() and not restored.exists() and not published.exists(), 'historical_restore_new_output')
    require(shutil.disk_usage(BASE).free >= (65 if m40 else 17)*GIB and
            shutil.disk_usage(PRIMARY).free >= 72*GIB, 'historical_restore_initial_space')
    output.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3'); lease = disk = None
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (output, 'write'))], ttl_seconds=7200,
            demands=dict(slots=1, memory_bytes=3*GIB, disk_bytes=GIB))
        disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access='write') for p in (restored, published)],
            ttl_seconds=7200, demands=dict(disk_bytes=GIB if m40 else 8*GIB))
        write(output/'reservations.json', dict(worker=lease, primary=disk))
        package = restored/'package'; package.mkdir(parents=True)
        for key, name in [('bundle', 'bundle.json'), ('primary', 'primary.tar.xz'), ('catalogue', 'original-typed-catalogue.json')]:
            materialize(q[key], package/name, context)
        bundle = load(package/'bundle.json')
        require(bundle['schema_version'] == 2 and
                (len(bundle['members']), bundle['expanded_bytes']) ==
                {1:(8227,3735819369),2:(9967,3688757134),3:(2535,810218002)}[q['schema_version']],
                'historical_restore_primary_inventory')
        require(bundle['expanded_bytes']+q['primary']['bytes']+q['bundle']['bytes']+1024**2 <= (GIB if m40 else 8*GIB),
                'historical_restore_declared_volume_reserve_exceeded')
        receipt = restore_native_bundle(package/'bundle.json', restored/'source', compatibility=RETAIN_ALIASES)
        physical = {}
        for case in catalogue['cases']:
            projection = case['physical_DATA']; name = Path(projection['output']['path']).name
            path = restored/'source/audit'/name; record = file_record(path)
            require((record['size'], record['sha256']) == (projection['output']['size'], projection['output']['sha256']),
                    'historical_restore_physical_projection_changed')
            data = load(path); audit = audit_physical_model_data(data)
            require(data['source_boundary']['kind'] == 'timelearner_stopped_state' and
                    data['model_revision'] == case['model_revision'], 'historical_restore_actual_boundary_changed')
            physical[case['profile_id']] = dict(file=record, audit=audit, source_boundary=data['source_boundary'],
                configuration=data['configuration'], original_source=projection['source'],
                captured_per_input=data['neuron']['metadata']['training']['captured_per_input'])
        require(source_closure(sdk) == before and shutil.disk_usage(PRIMARY).free >= 64*GIB, 'historical_restore_source_or_floor_changed')
        result = dict(kind='dendr_timelearner2_historical_restore_result', schema_version=1,
            execution='completed', validity='valid', catalogue=q['catalogue'], bundle=q['bundle'], primary=q['primary'],
            restoration=receipt, physical_cases=physical, original_source_files_deleted=0,
            new_native_model_calls=0, scientific_trains=0, source_evidence_reaudit_complete=False, scientific_verdict=None)
        if m40:result['accepted_independent_training_audit'] = q['accepted_independent_audit']
        write(output/'result.json', result); reference = store(output/'result.json', context)
        published.mkdir(); write_json_record(published/'restoration.json.archive.json', reference, output_root=published)
        write(output/'terminal.json', dict(execution='completed', validity='valid', reference=reference, scientific_trains=0))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None)); raise
    finally:
        if disk:volume.release(disk['token'], note='Historical production container fully restored without Native execution')
        if lease:registry.release(lease['token'], note='Historical restore and physical DATA reads closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
