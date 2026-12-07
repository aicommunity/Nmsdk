"""One isolated Linux SDK build on existing Elder or M40 resource registries.

Source transport reuses git_source_restore. No old SDK, build or native job is
updated. New cache bytes belong to the explicitly identified study primary.
Run only in the declared systemd unit; build success is not Native admission.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import traceback

GIB = 1024**3
BASE = Path('/home/user/dendr-timelearner2')
HOST_BASE = Path('/home/user/timelearner-refactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = read(controls/'request.json'); job = controls.name
    version = q['schema_version']
    assert version in (1, 2, 3)
    BASE = Path('/home/user/dendr-timelearner2') if version == 1 else Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
    HOST_BASE = Path('/home/user/timelearner-refactor') if version == 1 else Path('/media/user/Data/TimeLearnerRefactor')
    framework = HOST_BASE/('framework-initial-threshold-normal-a4' if version == 1 else 'framework-configured-probe-ownership-asan-h14')
    PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_native_sdk_build'
    assert version == 1 or q['worker_host'] == 'M40'
    assert re.fullmatch(r'[a-z0-9][a-z0-9-]{0,100}', job) and q['job_id'] == job
    assert BASE.resolve(strict=True) == BASE and PRIMARY.resolve(strict=True) == PRIMARY
    assert q['unit'] == 'dendr-timelearner2-'+job
    group = Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2]
    assert group.endswith('/'+q['unit']+'.service'), 'study_build_requires_own_unit'
    members = Path('/sys/fs/cgroup')/group.lstrip('/')/'cgroup.procs'
    output = BASE/'readbacks'/job; sdk = BASE/'sdk'/job; runtime = BASE/'runtime'/job
    cache = (PRIMARY if version == 1 else BASE)/'build-cache'/job; packets = Path(q['packet_root'])
    assert packets.parent == PRIMARY/'incoming' and packets.resolve(strict=True) == packets
    assert all(not p.exists() for p in (output, sdk, runtime, cache))
    assert all(p.parent.is_dir() for p in (output, sdk, runtime, cache))
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    bootstrap = controls/'git_source_restore.py'
    assert hashlib.sha256(bootstrap.read_bytes()).hexdigest() == q['restore_helper_sha256']
    spec = importlib.util.spec_from_file_location('dendr_build_restore', bootstrap)
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    registry_helper = controls/'resource_reservations.py'
    assert hashlib.sha256(registry_helper.read_bytes()).hexdigest() == q['reservation_helper_sha256']
    registry_spec = importlib.util.spec_from_file_location('dendr_build_reservations', registry_helper)
    registry_module = importlib.util.module_from_spec(registry_spec); registry_spec.loader.exec_module(registry_module)
    Reservations = registry_module.Reservations
    declaration_raw = (controls/'source-declaration.json').read_bytes()
    assert hashlib.sha256(declaration_raw).hexdigest() == q['source_declaration_sha256']
    declaration = json.loads(declaration_raw)
    assert declaration['kind'] == 'dendr_timelearner2_sdk_source_declaration'
    assert set(r['relative'] for r in declaration['repositories']) == {
        'root', 'Bin', 'Rdk', 'Libraries/Rdk-BasicLib', 'Libraries/Rdk-CvBasicLib',
        'Libraries/Rdk-HardwareLib', 'Libraries/Nmsdk-MotionControlLib', 'Libraries/Nmsdk-PulseLib'}
    assert len(declaration['repositories']) == 8
    assert sum(sum(f['bytes'] for f in r['projection']['inventory'].values())
               for r in declaration['repositories']) <= 2*GIB
    assert q['maximum_local_bytes'] == (8 if version == 1 else 24)*GIB
    assert q['maximum_primary_bytes'] == (16 if version == 1 else 0)*GIB
    assert q['memory_bytes'] == 16*GIB
    local_floor = (16 if version == 1 else 64)*GIB
    assert shutil.disk_usage(BASE).free >= local_floor+q['maximum_local_bytes']
    assert shutil.disk_usage(PRIMARY).free >= 64*GIB+q['maximum_primary_bytes']
    output.mkdir()
    def progress(stage):
        pending = output/'progress.pending'; write(pending, dict(stage=stage))
        os.replace(pending, output/'progress.json')
    # Reserve using an exact copy of the existing standalone production helper;
    # the restored SDK must contain those same bytes before compilation.
    root = next(r for r in declaration['repositories'] if r['relative'] == 'root')
    assert read(PRIMARY/'archive.root.json') == dict(kind='nmsdk_structtrain_external_experiment_archive',
        schema_version=2, study_id='dendr-timelearner2', archive_id=q['archive_id'])
    assert read(PRIMARY/'study.root.json') == dict(kind='nmsdk_research_archive_storage', schema_version=1,
        study_id='dendr-timelearner2', archive_id=q['archive_id'], storage_id=q['storage_id'], role='primary')
    host = Reservations.open_existing(HOST_BASE/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(HOST_BASE/'resource-reservations-disk2tb.sqlite3') if version == 1 else None
    local_lease = disk_lease = None; thread = None; stop = threading.Event(); errors = []
    def guard():
        context.checked()
        assert shutil.disk_usage(BASE).free >= local_floor, 'study_build_local_floor'
        assert shutil.disk_usage(PRIMARY).free >= 64*GIB, 'study_build_primary_floor'
        local_scopes = (output, sdk, runtime) if version == 1 else (output, sdk, runtime, cache)
        assert sum(_allocated_output_bytes(p) for p in local_scopes if p.exists()) <= q['maximum_local_bytes'], 'study_build_local_ceiling'
        if version == 1 and cache.exists():
            assert _allocated_output_bytes(cache) <= q['maximum_primary_bytes'], 'study_build_primary_ceiling'
        if local_lease: host.heartbeat(local_lease['token'], ttl_seconds=18000)
        if disk_lease: volume.heartbeat(disk_lease['token'], ttl_seconds=18000)
    def watch():
        while not stop.wait(10):
            try: guard()
            except BaseException as error:
                errors.append(str(error)); write(output/'resource-limit.json', dict(error=str(error)))
                subprocess.run(['systemctl', '--user', 'kill', '--kill-whom=all', '--signal=SIGTERM', q['unit']+'.service'], check=True)
                return
    def command(name, arguments, timeout):
        guard()
        tool = BASE/'tools/ninja-1.11.1-r1/ninja' if version == 1 else Path('/usr/bin/gmake')
        assert file_record(tool)['sha256'] == q['ninja_sha256' if version == 1 else 'make_sha256']
        write(output/(name+'-command.json'), dict(arguments=arguments, timeout=timeout))
        with (output/(name+'-stdout.log')).open('xb') as stdout, (output/(name+'-stderr.log')).open('xb') as stderr:
            result = subprocess.run(arguments, cwd=cache, stdout=stdout, stderr=stderr, timeout=timeout,
                env=dict(os.environ, GIT_NO_LAZY_FETCH='1', PYTHONDONTWRITEBYTECODE='1',
                         CMAKE_BUILD_PARALLEL_LEVEL='2', TMPDIR=str(cache/'tmp')))
        write(output/(name+'-result.json'), dict(returncode=result.returncode, child_waited=True))
        assert result.returncode == 0 and not errors, name+'_failed'
    def namespace(directory):
        rows = {}
        for folder, dirs, files in os.walk(directory):
            dirs[:] = [n for n in dirs if n != '.git']
            for name in files:
                if name == '.git': continue
                path = Path(folder)/name
                assert not path.is_symlink()
                record = file_record(path)
                rows[path.relative_to(directory).as_posix()] = dict(bytes=record['size'], sha256=record['sha256'])
        return rows
    try:
        resources = [dict(path=str(p), access=a) for p,a in
            [(controls,'read'), (output,'write'), (sdk,'write'), (runtime,'write'),
             (framework,'read'), (Path(q['profile_cache']).parent,'read')]]
        resources += ([dict(path=str(BASE/'tools/ninja-1.11.1-r1'), access='read')] if version == 1 else
                      [dict(path=str(cache), access='write'), dict(path=str(packets), access='read')])
        local_lease = host.reserve('dtl2-'+job, resources,
            ttl_seconds=18000, demands=dict(slots=1, memory_bytes=q['memory_bytes'], disk_bytes=q['maximum_local_bytes']))
        if volume:
            disk_lease = volume.reserve('dtl2-'+job, [dict(path=str(cache), access='write'),
                dict(path=str(packets), access='read')], ttl_seconds=18000, demands=dict(disk_bytes=q['maximum_primary_bytes']))
        write(output/'reservations.json', dict(local=local_lease, primary=disk_lease))
        cache.mkdir(); (cache/'tmp').mkdir()
        progress('restore_root')
        helper.restore_repository(sdk, root['projection'], packets)
        sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
        from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, snapshot
        from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
        from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
        context = ArchiveContext(PRIMARY, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary')
        context.checked()
        for name, digest in [('dendr_native_build.py', q['worker_sha256']),
                             ('git_source_restore.py', q['restore_helper_sha256']),
                             ('resource_reservations.py', q['reservation_helper_sha256'])]:
            assert file_record(sdk/'Scripts/StructTrain/TimeLearner'/name)['sha256'] == digest
        thread = threading.Thread(target=watch, daemon=True); thread.start()
        progress('restore_source')
        for row in declaration['repositories']:
            if row['relative'] != 'root': helper.restore_repository(sdk/row['relative'], row['projection'], packets)
        before = source_closure(sdk); write(output/'source-before.json', before)
        before_namespace = namespace(sdk); write(output/'source-namespace-before.json', before_namespace)
        framework_before = namespace(framework); write(output/'framework-before.json', framework_before)
        cmake = '/usr/bin/cmake'; compiler = '/usr/bin/c++'
        tool = BASE/'tools/ninja-1.11.1-r1/ninja' if version == 1 else Path('/usr/bin/gmake')
        assert tool.is_file() and os.access(tool, os.X_OK)
        assert file_record(tool)['sha256'] == q['ninja_sha256' if version == 1 else 'make_sha256']
        profile_cache = Path(q['profile_cache'])
        expected_profile = 'build-traversal-native213-elder-du47' if version == 1 else 'build-terminal-portable-sdk-a8'
        assert profile_cache == HOST_BASE/expected_profile/'CMakeCache.txt'
        assert file_record(profile_cache)['sha256'] == q['profile_cache_sha256']
        if version in (2, 3):
            profile_text = profile_cache.read_text()
            assert 'NMSDK_REAL_MAKE_PROGRAM:FILEPATH=/usr/bin/gmake' in profile_text
            assert 'CMAKE_GENERATOR:INTERNAL=Unix Makefiles' in profile_text
            assert 'FETCHCONTENT_SOURCE_DIR_GOOGLETEST:PATH='+str(framework) in profile_text
            assert 'Qt6_DIR:PATH=/usr/lib/x86_64-linux-gnu/cmake/Qt6' in profile_text
        # The primary SMB mount is noexec. Ninja avoids executing the generated
        # make wrapper there; runnable targets remain on the local filesystem.
        options = [cmake, '-S', str(sdk), '-B', str(cache), '-G', 'Ninja' if version == 1 else 'Unix Makefiles',
            '-DCMAKE_MAKE_PROGRAM='+str(tool), '-DCMAKE_CXX_COMPILER='+compiler,
            '-DCMAKE_BUILD_TYPE=Release', '-DNMSDK_BUILD_PARALLEL_JOBS=2',
            '-DNMSDK_DEPLOY_ROOT='+str(runtime), '-DNMSDK_RESOURCE_ROOT='+str(sdk/'Bin'),
            '-DBUILD_TESTING=ON', '-DQT_MAJOR='+('5' if version == 1 else '6'),
            '-DQt'+('5' if version == 1 else '6')+'_DIR=/usr/lib/x86_64-linux-gnu/cmake/Qt'+('5' if version == 1 else '6'),
            '-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST='+str(framework),
            '-DFETCHCONTENT_UPDATES_DISCONNECTED=ON', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
            '-DNMSDK_FORCE_QT_FROM_VCPKG=OFF', '-DNO_MOTION_CONTROL=ON',
            '-DRDK_LLM_BUILD_EMBEDDED=OFF', '-DRDK_UNICODE_RUN=OFF',
            '-DNMSDK_BUILD_RECORDED_MODEL_INPUT_TESTS=ON', '-DNMSDK_ENABLE_INTERACTIVE_GUI_TESTS=OFF',
            '-DNMSDK_MOTIONCONTROLLIB_BUILD_CORE_ONLY=OFF', '-DNMSDK_PULSELIB_BUILD_CORE_ONLY=OFF',
            '-DNMSDK_TEST_CLASSIC_INPUT_ROUND_ROBIN=OFF', '-DRDK_BUILD_LEGACY_ENGINE_UNIT_TESTS=OFF']
        options += ['-DRDK_USE_'+name+'=OFF' for name in ['CUDA','DARKNET','LLM','MATLAB','ODESOLVER','OPENCV','PYTHON','SQL','TENSORFLOW']]
        progress('configure'); command('configure', options, 1800)
        targets = ['NeuroModelerConsole'] if version == 3 else ['NeuroModelerConsole', 'Test_PulseLib_StorageComponents']
        progress('build'); command('build', [cmake, '--build', str(cache), '--target', *targets, '--parallel', '2'], 10800)
        assert source_closure(sdk) == before
        assert namespace(sdk) == before_namespace and namespace(framework) == framework_before
        assert file_record(profile_cache)['sha256'] == q['profile_cache_sha256']
        for target in targets:
            write(output/(target+'-runtime.json'), snapshot(sdk, runtime/target,
                  runtime/'NeuroModelerConsole.ini', cache/'CMakeCache.txt'))
        progress('built_not_admitted')
        write(output/'terminal.json', dict(execution='completed', validity='valid',
            source_unchanged=True, built_targets=targets, native_tests_executed=False, scientific_trains=0, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None))
        raise
    finally:
        stop.set()
        if thread: thread.join(timeout=30)
        if set(map(int, members.read_text().split())) == {os.getpid()}:
            if disk_lease: volume.release(disk_lease['token'], note='Study SDK synchronous compiler children closed')
            if local_lease: host.release(local_lease['token'], note='Study SDK synchronous compiler children closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
