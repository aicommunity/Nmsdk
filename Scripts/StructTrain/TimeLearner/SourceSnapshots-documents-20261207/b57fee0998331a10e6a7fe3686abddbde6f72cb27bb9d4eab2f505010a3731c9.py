"""Render portable, already audited figure sources under existing host ledgers."""
from pathlib import Path
import _thread
import importlib.util
import json
import os
import shutil
import sys
import threading
import time
import traceback


def run(request):
    request = Path(request).resolve(strict=True)
    controls = request.parent
    q = json.loads(request.read_bytes())
    base, actor, output_root = (Path(q[k]) for k in ('base', 'actor', 'output_root'))
    metadata = base/'readbacks'/q['job_id']
    output = output_root/q['job_id']
    if sys.platform != 'linux' or controls != base/'requests'/q['job_id'] or metadata.exists() or output.exists():
        raise ValueError('prepared_gallery_renderer_scope')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(actor))
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes, _source_snapshot
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import file_record

    def require(value, reason):
        if not value:
            raise ValueError(reason)

    def load(path):
        return json.loads(Path(path).read_bytes())

    require(q['kind'] == 'timelearner_prepared_gallery_renderer' and q['schema_version'] == 1
            and base in (Path('/media/user/Data/TimeLearnerRefactor'),
                         Path('/home/user/timelearner-refactor'))
            and output_root == Path('/home/user/TimeLearnerCadenceOutputs')
            and base.resolve(strict=True) == base and output_root.resolve(strict=True) == output_root
            and actor.is_relative_to(base) and actor.resolve(strict=True) == actor,
            'prepared_gallery_renderer_owned_paths')
    require(file_record(Path(__file__))['sha256'] == q['worker_sha256']
            and file_record(controls/'renderer.py')['sha256'] == q['renderer_sha256'],
            'prepared_gallery_renderer_code_changed')
    group = Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':', 2)[-1].lstrip('/')
    require((group/'memory.max').read_text().strip() == str(q['memory_bytes'])
            and (group/'memory.swap.max').read_text().strip() == '0', 'prepared_gallery_renderer_kernel_limits')
    main = Reservations.open_existing(base/'resource-reservations.sqlite3')
    same_volume = base.stat().st_dev == output_root.stat().st_dev
    volume = main if same_volume else Reservations.open_existing(base/q['output_registry'])
    require(not main.disk_only and (same_volume or volume.disk_only), 'prepared_gallery_renderer_ledger_roles')
    require(shutil.disk_usage(base).free >= q['minimum_controller_free_bytes']+q['controller_disk_bytes']
            and shutil.disk_usage(output_root).free >= q['minimum_output_free_bytes']+q['maximum_output_bytes'],
            'prepared_gallery_renderer_disk_admission')
    require(not same_volume or shutil.disk_usage(base).free >=
            max(q['minimum_controller_free_bytes'], q['minimum_output_free_bytes'])+
            q['controller_disk_bytes']+q['maximum_output_bytes'],
            'prepared_gallery_renderer_combined_volume_admission')
    require(q['memory_bytes'] <= main.capacity['memory_bytes'] and main.capacity['slots'] >= 1
            and q['controller_disk_bytes']+(q['maximum_output_bytes'] if same_volume else 0)
                <= main.capacity['disk_bytes']
            and q['maximum_output_bytes'] <= volume.capacity['disk_bytes'], 'prepared_gallery_renderer_capacity')
    metadata.mkdir()
    log = (metadata/'worker.log').open('x', encoding='utf8', buffering=1)
    sys.stdout = sys.stderr = log

    def write(name, value):
        return write_json_record(metadata/name, value, output_root=metadata)['file']

    begun = time.monotonic()
    main_lease = output_lease = thread = None
    stop = threading.Event()
    errors = []

    def guard():
        require(not errors and not (controls/'cancel.request').exists(), 'prepared_gallery_renderer_cancel_or_monitor')
        require(time.monotonic()-begun < q['maximum_wall_seconds'], 'prepared_gallery_renderer_wall_budget')
        require(shutil.disk_usage(base).free >= q['minimum_controller_free_bytes']
                and shutil.disk_usage(output_root).free >= q['minimum_output_free_bytes'], 'prepared_gallery_renderer_disk_floor')
        require(_allocated_output_bytes(metadata) <= q['controller_disk_bytes']
                and (not output.exists() or _allocated_output_bytes(output) <= q['maximum_output_bytes']),
                'prepared_gallery_renderer_output_budget')

    def watched():
        while not stop.wait(10):
            try:
                guard()
                main.heartbeat(main_lease['token'], ttl_seconds=300)
                if output_lease is not None:
                    volume.heartbeat(output_lease['token'], ttl_seconds=300)
            except BaseException as error:
                errors.append(repr(error))
                _thread.interrupt_main()
                return

    try:
        write('owner.json', dict(pid=os.getpid(), start_ticks=Path('/proc/self/stat').read_text().rsplit(') ', 1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(), unit=q['unit']))
        before = _source_snapshot(actor, q['actor_commit'])
        resources = [dict(path=str(p), access=a) for p, a in (
            (actor, 'read'), (controls, 'read'), (metadata, 'write'),
            (Path(q['archive_root']), 'read'), (Path(q['data_root'])/'archive', 'read'))]
        if same_volume:
            resources.append(dict(path=str(output), access='write'))
        main_lease = main.reserve(q['job_id'], resources, ttl_seconds=300,
            demands=dict(slots=1, memory_bytes=q['memory_bytes'],
                disk_bytes=q['controller_disk_bytes']+(q['maximum_output_bytes'] if same_volume else 0)))
        if not same_volume:
            output_lease = volume.reserve(q['job_id'], [dict(path=str(output), access='write')], ttl_seconds=300,
                demands=dict(disk_bytes=q['maximum_output_bytes']))
        write('reservations.json', dict(main=main_lease, output=output_lease))
        output.mkdir()
        thread = threading.Thread(target=watched, daemon=True)
        thread.start()
        archive, data = Path(q['archive_root']), Path(q['data_root'])
        catalogue_path = resolve(q['catalogue'], archive, data_root=data)
        catalogue = load(catalogue_path)
        require(catalogue['kind'] == 'timelearner_prepared_scientific_gallery_primary'
                and catalogue['schema_version'] == 1 and catalogue['observations'] == q['expected_observations'],
                'prepared_gallery_renderer_catalogue')
        package = output/'package'
        package.mkdir()
        for name in ('bundle.json', 'primary.tar.xz'):
            source = resolve(catalogue['objects'][name], archive, data_root=data)
            shutil.copyfile(source, package/name)
            record = file_record(package/name)
            require(record['sha256'] == catalogue['objects'][name]['sha256']
                    and record['size'] == catalogue['objects'][name]['bytes'], 'prepared_gallery_renderer_copy_changed')
        guard()
        restoration = restore_native_bundle(package/'bundle.json', output/'restored')
        write('restoration.json', restoration)
        sources = output/'restored/prepared/sources.json'
        binding = file_record(sources)
        trials = load(sources)['trials']
        require(len(trials) == q['expected_observations']
                and {r['model_revision'] for r in trials} == {catalogue['model_revision']},
                'prepared_gallery_renderer_source_set')
        groups = {r['case_id'] for r in trials}
        require(len(groups) == 1, 'prepared_gallery_renderer_single_model_groups')
        os.environ['MPLCONFIGDIR'] = str(output/'mpl-config')
        module_spec = importlib.util.spec_from_file_location(
            'Scripts.StructTrain.TimeLearner.publications.prepared_figure_renderer', controls/'renderer.py')
        renderer = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(renderer)
        manifests = []
        for channel in ('soma', 'lt_potential'):
            guard()
            write(channel+'-started.json', dict(channel=channel, observations=len(trials), new_Native_calls=0))
            result = renderer.render(sources, output/channel, matplotlib_libs=q['plotting_site'], channel_source=channel,
                decision_thresholds=None if channel == 'soma' else {g: catalogue['threshold'] for g in groups})
            require(len(result['figures']) == q['expected_observations'], 'prepared_gallery_renderer_figure_inventory')
            manifests.append(dict(channel=channel, manifest=file_record(output/channel/'manifest.json'),
                figures=len(result['figures']), matplotlib_version=result['matplotlib_version']))
            write(channel+'-completed.json', manifests[-1])
        require(file_record(sources) == binding and _source_snapshot(actor, q['actor_commit']) == before,
                'prepared_gallery_renderer_sources_changed')
        guard()
        write('terminal.json', dict(execution='completed', validity='valid', output=str(output), manifests=manifests,
            source_catalogue=q['catalogue'], observations=q['expected_observations'],
            source_model_revision=catalogue['model_revision'], original_training_outcome=catalogue['original_training_outcome'],
            source_primary_members_verified=restoration['archive_members_verified'],
            report_cache_publication_complete=False, manual_visual_QA_complete=False,
            classifications_recomputed_by_renderer=False, new_Native_calls=0, scientific_verdict=None))
    except BaseException as error:
        write('failure.json', dict(reason=repr(error), traceback=traceback.format_exc(), monitor_errors=errors,
            source_experiments_not_restarted=True, new_Native_calls=0))
        raise
    finally:
        stop.set()
        if thread is not None:
            thread.join(15)
        if output_lease is not None:
            volume.release(output_lease['token'], note='Prepared figure rendering closed; derived files retained.')
        if main_lease is not None:
            main.release(main_lease['token'], note='Figure controller closed; no Native launched.')


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    run(Path(__file__).with_name('request.json'))
