"""Independent complete-corpus read after the declared source campaign closes.

No Native process is started. Both published inventories and all 5600 traces
are re-read before issuing source admission; neural admission remains separate.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import threading
import time
import traceback

BASE = Path('/home/user/dendr-timelearner2')
HOST = Path('/home/user/timelearner-refactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_source_admission' and q['schema_version'] == 1
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    group = Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    assert q['source_job'] == 'source-confirmation-20261207-a1'
    # This bounded queue phase performs no SDK/data audit and owns no Native.
    deadline = time.monotonic()+3600
    while True:
        try:
            observed = subprocess.run(['systemctl', '--user', 'show', 'dendr-timelearner2-'+q['source_job'],
                '-p', 'LoadState', '-p', 'ActiveState'], capture_output=True, text=True, timeout=30)
            state = dict(line.split('=', 1) for line in observed.stdout.splitlines() if '=' in line)
            if observed.returncode == 0 and (state.get('LoadState') == 'not-found' or
                                            state.get('ActiveState') in ('inactive', 'failed')):break
        except (subprocess.TimeoutExpired, OSError):pass
        if time.monotonic() >= deadline:raise RuntimeError('source_admission_wait_budget_exhausted')
        time.sleep(10)
    source = BASE/'readbacks'/q['source_job']
    terminal = json.loads((source/'terminal.json').read_bytes())
    assert terminal['execution'] == 'completed' and terminal['validity'] == 'valid'
    assert not (source/'failure.json').exists()
    sdk = BASE/'sdk/source-telemetry-sdk-20261207-a1'
    sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import resolve, store
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    reader_path = controls/'dendr_corpus.py'
    require(file_record(reader_path)['sha256'] == q['reader_sha256'], 'source_admission_reader_changed')
    spec = importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.dendr_corpus_admission_reader', reader_path)
    reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
    corpus = Path(q['corpus_root']).resolve(strict=True)
    require(corpus.parent == PRIMARY/'incoming' and file_record(corpus/'index.json')['sha256'] == q['corpus_index_sha256'],
            'source_admission_corpus_scope')
    historical = PRIMARY/'historical-input-cache/historical-source-20261207-a4'
    confirmation = PRIMARY/'historical-input-cache'/q['source_job']
    output = BASE/'readbacks'/q['job_id']; published = PRIMARY/'runs'/q['job_id']
    require(not output.exists() and not published.exists(), 'source_admission_new_output')
    require(shutil.disk_usage(BASE).free >= 17*GIB and shutil.disk_usage(PRIMARY).free >= 65*GIB,
            'source_admission_initial_space')
    output.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(HOST/'resource-reservations-disk2tb.sqlite3')
    lease = disk = thread = None; stop = threading.Event(); errors = []
    before = source_closure(sdk)
    def monitor():
        while not stop.wait(10):
            try:
                require(shutil.disk_usage(BASE).free >= 16*GIB and shutil.disk_usage(PRIMARY).free >= 64*GIB,
                        'source_admission_disk_floor')
                if lease:registry.heartbeat(lease['token'], ttl_seconds=10800)
                if disk:volume.heartbeat(disk['token'], ttl_seconds=10800)
            except BaseException as error:errors.append(str(error));return
    def inventory(root, reference):
        bundle = load(resolve(reference, context))
        require(bundle['kind'] == 'compact_native_primary' and bundle['schema_version'] == 2,
                'source_admission_primary_wire')
        total = 0
        for name, row in bundle['members'].items():
            relative = PurePosixPath(name)
            require(not relative.is_absolute() and '..' not in relative.parts and str(relative) == name,
                    'source_admission_primary_path')
            path = root.joinpath(*relative.parts)
            require(path.resolve(strict=True).is_relative_to(root) and not path.is_symlink(),
                    'source_admission_restored_alias')
            actual = file_record(path)
            require((actual['size'], actual['sha256']) == (row['bytes'], row['sha256']),
                    'source_admission_restored_bytes_changed')
            total += row['bytes']
        return dict(reference=reference, verified_members=len(bundle['members']), verified_bytes=total)
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (sdk, 'read'), (source, 'read'), (output, 'write'))],
            ttl_seconds=10800, demands=dict(slots=1, memory_bytes=2*GIB, disk_bytes=GIB))
        disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((corpus, 'read'), (historical, 'read'), (confirmation, 'read'), (published, 'write'))],
            ttl_seconds=10800, demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json', dict(worker=lease, primary=disk))
        thread = threading.Thread(target=monitor, daemon=True); thread.start()
        closures = load(source/'native-closures.json'); require(closures['all_processes_closed'], 'source_admission_writers_live')
        observed = []
        for row in closures['cases']:
            case = Path(row['output']).resolve(strict=True)
            require(case.is_relative_to(source/'source-primary/cases'), 'source_admission_foreign_kernel_group')
            state = inspect(case/'process/contained'); require(state['all_processes_closed'], 'source_admission_kernel_live')
            observed.append(dict(case=str(case), state=state))
        write(output/'fresh-native-closures.json', dict(all_processes_closed=True, cases=observed))
        old_ref = load(PRIMARY/'runs/historical-source-20261207-a4/bundle/bundle.json.archive.json')
        new_ref = terminal['references']['bundle/bundle.json']
        checked = [inventory(historical, old_ref), inventory(confirmation, new_ref)]
        write(output/'inventories.json', dict(verified=checked))
        result = reader.audit_corpus_confirmation(corpus, historical/'source/cases', confirmation/'source/cases')
        require(not errors and source_closure(sdk) == before, 'source_admission_guard_or_source_changed')
        result.update(primary_inventories=checked, fresh_native_closures=file_record(output/'fresh-native-closures.json'),
            reader_code=file_record(reader_path), controller_root_commit=q['controller_root_commit'])
        write(output/'admission.json', result)
        reference = store(output/'admission.json', context); published.mkdir()
        write_json_record(published/'admission.json.archive.json', reference, output_root=published)
        write(output/'terminal.json', dict(kind='dendr_timelearner2_source_admission_result', schema_version=1,
            execution='completed', validity='valid', reference=reference, source_conditions=20,
            scientific_source_windows=5600, neural_training_admitted=False, scientific_trains=0, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), exception_type=type(error).__name__,
            traceback=traceback.format_exc(), scientific_verdict=None)); raise
    finally:
        stop.set()
        if thread:thread.join(timeout=30)
        if disk:volume.release(disk['token'], note='Independent source read closed; no Native started')
        if lease:registry.release(lease['token'], note='Independent source read closed; no Native started')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
