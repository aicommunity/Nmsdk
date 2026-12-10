"""Zero-tick actual-model admission of the relocated Console on Worker4/.12."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def write(path, value):
    with path.open('x') as stream:json.dump(value, stream, indent=2); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    jump12 = q['schema_version'] == 2
    m40 = q['schema_version'] == 4
    base = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    host = Path('/media/user/Data/TimeLearnerRefactor') if m40 else (Path('/home/user/timelearner-refactor') if jump12 else Path('/home/user/Nmsdk-experiments'))
    assert q['schema_version'] in (1, 2, 3, 4) and q['kind'] == ('dendr_timelearner2_relocated_runtime_gate' if jump12 or m40 else
        'dendr_timelearner2_worker4_runtime_gate')
    if jump12:assert q['worker_host'] == 'Jump12'
    if m40:assert q['worker_host']=='M40' and q['runtime_job_id']=='m40-console-reuse-20261210-a1'
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    assert hashlib.sha256((controls/'job.json').read_bytes()).hexdigest() == q['native_job_file_sha256']
    sdk = base/'sdk/historical-python-support-20261207-a1'; sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import run_job, audit_run_manifest
    from Scripts.StructTrain.TimeLearner.native_evidence import load
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    primary = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    context = ArchiveContext(primary, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    runtime_id = ('jump12-console-reuse-20261207-a1' if jump12 else 'worker4-console-reuse-20261207-a1')
    if q['schema_version'] == 3:
        assert q['worker_host'] == 'Worker4' and q['runtime_job_id'] == 'worker4-console-reuse-20261210-a1'
        runtime_id = q['runtime_job_id']
    if m40:runtime_id=q['runtime_job_id']
    runtime_path = base/'readbacks'/runtime_id/'NeuroModelerConsole-runtime.json'
    runtime = load(runtime_path); before = source_closure(sdk); assert before == runtime['source_closure']
    output = base/'readbacks'/q['job_id']; assert not output.exists(); output.mkdir()
    registry = Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3')
    lease = disk = None; case = output/'case'
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (runtime_path.parent, 'read'), (output, 'write'))],
            ttl_seconds=1800, demands=dict(slots=1, memory_bytes=4*1024**3, disk_bytes=2*1024**3))
        published = primary/'runs'/q['job_id']
        disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access='write') for p in
            (primary/'objects', published)], ttl_seconds=1800, demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json', dict(worker=lease, primary=disk))
        policy = dict(kind='timelearner_native_process_policy', schema_version=1, backend='bound_cgroup',
            memory_bytes=2*1024**3, tasks=64, cooperative_capture=True)
        process = run_job('preflight', controls/'job.json', None, runtime_path, case, 900, process_policy=policy)
        assert process['execution'] == 'completed' and process['validity'] == 'valid'
        audit_run_manifest(case/'run-manifest.json')
        execution = load(case/'native/execution.json')
        assert execution['model_ticks'] == 0 and execution['training_started'] is False
        assert execution['model_revision'] == q['expected_initial_model_revision']
        assert source_closure(sdk) == before
        record = dict(kind=('dendr_timelearner2_relocated_runtime_admission' if jump12 or m40 else
            'dendr_timelearner2_worker4_runtime_admission'), schema_version=1,
            worker_host='M40' if m40 else ('Jump12' if jump12 else 'Worker4'),
            execution='completed', validity='valid', runtime_fingerprint=runtime['runtime_fingerprint'],
            actual_initial_model_revision=execution['model_revision'], expected_initial_model_revision=q['expected_initial_model_revision'],
            actual_native_model_ticks=0, physical_windows=0, scientific_trains=0, source_unchanged=True,
            actual_loaded_files_and_whole_group_checked=True, native_preflight_independently_reaudited=True,
            admission_scope='relocated Console and this cold canonical 1nF/2000Hz model; historical DATA imports remain checked per case')
        write(output/'result.json', record); reference = store(output/'result.json', context)
        published.mkdir(); write_json_record(published/'admission.json.archive.json', reference, output_root=published)
        write(output/'terminal.json', dict(**record, reference=reference))
    finally:
        from Scripts.StructTrain.TimeLearner.contained_process import inspect
        closed = not (case/'process/contained/request.json').exists() or inspect(case/'process/contained')['all_processes_closed']
        if closed:
            if disk:volume.release(disk['token'], note='Relocated runtime zero-tick native admission archived')
            if lease:registry.release(lease['token'], note='Relocated runtime zero-tick native preflight closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
