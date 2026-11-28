"""Build preregistered native SDK variants without updating existing runtimes.

Git packs pin eight independent repositories. Object files may live on a shared
filesystem; runnable outputs remain on the declared executable filesystem.
Build success and source closure do not admit a scientific experiment.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import threading
import time
import traceback


def load(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def wanted(name, prefixes):
    return any(name.startswith(p) if p.endswith('/') else name == p for p in prefixes)


def run(controls):
    controls = Path(controls).resolve(strict=True)
    q = load(controls/'request.json')
    base = Path(q['execution_root'])
    data = Path(q['data_root'])
    cache = Path(q['build_cache'])
    packets = Path(q['packet_root'])
    output = Path(q['output'])
    resume = q.get('resume_closed_baseline')
    assert sys.platform == 'linux' and base == Path('/home/user/timelearner-refactor')
    assert base.resolve(strict=True) == base and controls.parent == base/'controls'
    assert data == Path('/mnt/disk2tb/Nmsdk-StructTrainExpData') and data.resolve(strict=True) == data
    marker = load(data/'data.root.json')
    assert marker['storage_id'] == '53aa6baa-14da-4688-b16c-7bbd52b8dae3' and marker['not_an_archive_root_alias']
    assert cache.parent == data/'cache/timelearner' and output.parent == base/'readbacks'
    assert packets.parent == data/'cache/timelearner' and packets.resolve(strict=True) == packets
    volume_database = Path(q['volume_registry'])
    assert volume_database.parent == base
    assert (cache.is_dir() if resume is not None else not cache.exists()) and not output.exists()
    assert q['kind'] == 'timelearner_linux_native_sdk_build' and q['schema_version'] == 1
    sources = {k:Path(v) for k,v in q['sources'].items()}
    runtimes = {k:Path(v) for k,v in q['runtimes'].items()}
    assert set(sources) == set(runtimes) == {'baseline','candidate'}
    assert all(p.parent == base for p in [*sources.values(),*runtimes.values()])
    if resume is None:
        assert all(not p.exists() for p in [*sources.values(),*runtimes.values()])
    else:
        assert all(p.is_dir() for p in sources.values())
        assert runtimes['baseline'].is_dir() and not runtimes['candidate'].exists()
    assert q['job_id'] == controls.name and q['unit'] == 'timelearner-'+controls.name
    assert q['minimum_root_free_bytes'] > 0 and q['maximum_root_new_bytes'] > 0
    assert q['minimum_data_free_bytes'] > 0 and q['maximum_data_new_bytes'] > 0
    sys.dont_write_bytecode = True
    sys.path.insert(0,q['actor'])
    from Scripts.StructTrain.TimeLearner.runtime import file_record, source_closure, snapshot
    from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot, _allocated_output_bytes
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    assert file_record(Path(__file__))['sha256'] == q['worker_sha256']
    output.mkdir()
    log = (output/'worker.log').open('x',encoding='utf-8',buffering=1)
    saved_stdout, saved_stderr = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = log
    lease = registry = volume_lease = volume_registry = None
    stop = threading.Event()
    errors = []
    thread = None

    def progress(stage, **values):
        temporary = output/'progress.pending'
        write(temporary,dict(stage=stage,**values))
        os.replace(temporary,output/'progress.json')

    def git(directory, *arguments, raw=None):
        result = subprocess.run(['git','-C',str(directory),'-c','core.autocrlf=false',
            '-c','gc.auto=0','-c','maintenance.auto=false',*arguments],input=raw,capture_output=True,
            timeout=300,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
        with (output/'git-commands.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(dict(directory=str(directory),arguments=arguments,
                returncode=result.returncode,stderr=result.stderr.decode(errors='replace')[-1200:]))+'\n')
        if result.returncode:
            raise RuntimeError('SDK_git_failed:'+str(arguments)+':'+result.stderr.decode(errors='replace')[-1200:])
        return result.stdout

    def namespace(directory):
        result = {}
        for path, children, files in os.walk(directory):
            children[:] = [n for n in children if n != '.git']
            for name in files:
                if name == '.git':
                    continue
                p = Path(path)/name
                assert not p.is_symlink()
                row = file_record(p)
                result[p.relative_to(directory).as_posix()] = dict(size=row['size'],sha256=row['sha256'])
        return result

    root_scopes = [controls,output,*sources.values(),*runtimes.values()]

    def usage():
        root_used = sum(_allocated_output_bytes(p) for p in root_scopes if p.exists())
        data_used = _allocated_output_bytes(cache) if cache.exists() else 0
        return root_used,data_used

    def guard():
        root_used,data_used = usage()
        assert shutil.disk_usage(base).free >= q['minimum_root_free_bytes'],'SDK_root_free_floor'
        assert root_used <= q['maximum_root_new_bytes'],'SDK_root_output_ceiling'
        assert shutil.disk_usage(data).free >= q['minimum_data_free_bytes'],'SDK_data_free_floor'
        assert data_used <= q['maximum_data_new_bytes'],'SDK_data_output_ceiling'
        if lease is not None:
            registry.heartbeat(lease['token'],ttl_seconds=25200)
        if volume_lease is not None:
            volume_registry.heartbeat(volume_lease['token'],ttl_seconds=25200)

    def watch():
        while not stop.wait(10):
            try:
                guard()
            except BaseException as error:
                errors.append(str(error))
                write(output/'resource-limit.json',dict(error=str(error),only_owned_unit_stopped=True))
                own = Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
                assert own.endswith('/'+q['unit']+'.service')
                subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',
                                q['unit']+'.service'],check=True)
                return

    def command(label, arguments, seconds):
        guard()
        write(output/(label+'-command.json'),dict(arguments=[str(v) for v in arguments],timeout=seconds))
        with (output/(label+'-stdout.log')).open('xb') as stdout,(output/(label+'-stderr.log')).open('xb') as stderr:
            result = subprocess.run([str(v) for v in arguments],cwd=cache,stdout=stdout,stderr=stderr,
                timeout=seconds,env={**os.environ,'GIT_NO_LAZY_FETCH':'1','PYTHONDONTWRITEBYTECODE':'1',
                    'CMAKE_BUILD_PARALLEL_LEVEL':'2','TMPDIR':str(cache/'tmp')})
        write(output/(label+'-result.json'),dict(returncode=result.returncode,child_waited=True))
        assert result.returncode == 0 and not errors,label+'_failed'

    def restore(repository, projection):
        repository.mkdir(parents=True,exist_ok=True)
        assert not any(repository.iterdir())
        name = projection['pack']['path']
        assert PurePosixPath(name).name == name
        packet = packets/name
        record = file_record(packet)
        assert (record['size'],record['sha256']) == (projection['pack']['bytes'],projection['pack']['sha256'])
        git(repository,'init','--quiet')
        git(repository,'index-pack','--stdin','--promisor',raw=packet.read_bytes())
        revision = projection['commit']
        (repository/'.git/shallow').write_bytes((revision+'\n').encode())
        for arguments in [('config','core.repositoryformatversion','1'),
                ('config','extensions.partialClone','source-projection'),
                ('config','remote.source-projection.promisor','true'),
                ('config','remote.source-projection.url','file:///nonexistent-offline-SDK-projection'),
                ('config','core.autocrlf','false'),('config','gc.auto','0'),
                ('config','maintenance.auto','false'),('sparse-checkout','init','--no-cone'),
                ('sparse-checkout','set','--no-cone','!/*',*('/'+p for p in projection['prefixes'])),
                ('-c','submodule.recurse=false','checkout','--detach',revision)]:
            git(repository,*arguments)
        assert Path(git(repository,'rev-parse','--show-toplevel').decode().strip()) == repository
        selected = 0
        for name,row in projection['inventory'].items():
            if not wanted(name,projection['prefixes']):
                continue
            p = repository/name
            assert p.is_file() and not p.is_symlink()
            observed = file_record(p)
            assert (observed['size'],observed['sha256']) == (row['bytes'],row['sha256']),name
            selected += 1
        assert selected == projection['selected_files']
        assert not git(repository,'status','--porcelain','--untracked-files=all','--ignore-submodules=all')

    def offload_archives(runtime, variant):
        # Linkers are closed. Only newly built regular ar archives are moved;
        # executable/shared-library bytes and their paths remain unchanged.
        own = Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
        assert own.endswith('/'+q['unit']+'.service')
        pids = (Path('/sys/fs/cgroup')/own.lstrip('/')/'cgroup.procs').read_text().split()
        assert set(map(int,pids)) == {os.getpid()},'SDK_compiler_descendant_still_present'
        rows = []
        for source in sorted(runtime.rglob('*.a')):
            assert source.is_file() and not source.is_symlink() and source.resolve(strict=True).is_relative_to(runtime)
            with source.open('rb') as stream:
                assert stream.read(8) == b'!<arch>\n','SDK_not_regular_static_archive'
            before = file_record(source)
            archive_root = cache/('static-archives-'+q['job_id'] if resume is not None else 'static-archives')
            target = archive_root/variant/source.relative_to(runtime)
            assert target.is_relative_to(cache) and not target.exists()
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
            # The copy is closed and still must match its immutable source.
            # CIFS may refresh inode/mtime metadata on the first read after
            # close. Preserve those diagnostics and require two stable exact
            # reads; never relax the normal file_record/runtime auditor.
            previous = None
            stable = 0
            diagnostics = []
            for _ in range(12):
                try:
                    after = file_record(target)
                except RuntimeError as error:
                    if not str(error).startswith('file changed during provenance capture:'):
                        raise
                    diagnostics.append(str(error))
                    previous = None
                    stable = 0
                    time.sleep(.5)
                    continue
                assert (after['size'],after['sha256']) == (before['size'],before['sha256'])
                stable = stable+1 if after == previous else 1
                previous = after
                if stable >= 2:
                    break
                time.sleep(.5)
            else:
                raise RuntimeError('SDK_closed_archive_copy_never_stabilized:'+str(target))
            assert (after['size'],after['sha256']) == (before['size'],before['sha256']) and file_record(source) == before
            source.unlink()
            rows.append(dict(original=before,retained=after,kind='closed_build_static_archive_cache',
                             stable_exact_reads=stable,first_read_diagnostics=diagnostics))
        write(output/(variant+'-static-archives.json'),rows)

    try:
        write(output/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],
            boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
        before_actor = _source_snapshot(Path(q['actor']),q['actor_commit'])
        write(output/'actor-before.json',before_actor)
        before_framework = namespace(Path(q['gtest_source']))
        write(output/'gtest-before.json',before_framework)
        declaration_path = controls/'source-declaration.json'
        assert file_record(declaration_path)['sha256'] == q['source_declaration_sha256']
        declaration = load(declaration_path)
        assert declaration['identical_Root_source_inventories'] and declaration['only_changed_Pulse_file'] == ['Core/TimeLearner/BoundedTraining.cpp']
        assert set(declaration['variants']) == {'baseline','candidate'}
        assert shutil.which(q['ninja']) and Path(q['cmake']).is_file() and Path(q['compiler']).is_file()
        previous_output = None
        if resume is not None:
            assert type(resume) is dict and set(resume) == {'controls','output','control_commit'}
            previous_controls = Path(resume['controls'])
            previous_output = Path(resume['output'])
            assert previous_controls.parent == base/'controls' and previous_controls != controls
            assert previous_output.parent == base/'readbacks' and previous_output != output
            assert previous_controls.resolve(strict=True) == previous_controls
            assert previous_output.resolve(strict=True) == previous_output
            assert git(previous_controls,'rev-parse','HEAD').decode().strip() == resume['control_commit']
            previous_request = load(previous_controls/'request.json')
            assert 'resume_closed_baseline' not in previous_request
            assert previous_request['output'] == str(previous_output)
            for key in ['sources','runtimes','build_cache','packet_root','source_declaration_sha256',
                        'gtest_source','cmake','compiler','ninja']:
                assert previous_request[key] == q[key], 'SDK_resume_profile_changed:'+key
            owner = load(previous_output/'owner.json')
            try:
                bits = Path('/proc',str(owner['pid']),'stat').read_text().rsplit(')',1)[1].split()
                assert (bits[19] != str(owner['start_ticks']) or bits[0] in ('Z','X') or
                        Path('/proc/sys/kernel/random/boot_id').read_text().strip() != owner['boot_id'])
            except FileNotFoundError:
                pass
            state = subprocess.run(['systemctl','--user','show',previous_request['unit']+'.service',
                '-p','LoadState','-p','MainPID','-p','ControlGroup'],capture_output=True,text=True)
            values = dict(line.split('=',1) for line in state.stdout.splitlines() if '=' in line)
            assert values.get('LoadState') == 'not-found' or state.returncode == 0
            if values.get('LoadState') != 'not-found':
                assert values.get('MainPID') == '0'
                group = values.get('ControlGroup')
                if group:
                    members = Path('/sys/fs/cgroup')/group.lstrip('/')/'cgroup.procs'
                    assert not members.exists() or not members.read_text().split()
            assert load(previous_output/'progress.json') == dict(stage='build',variant='baseline')
            assert load(previous_output/'baseline-build-result.json')['returncode'] == 0
            failure = load(previous_output/'failure.json')
            assert failure['error'].startswith('file changed during provenance capture: '+str(cache/'static-archives')+'/')
            assert not (previous_output/'candidate-configure-command.json').exists()
            for target in ['NeuroModelerConsole','Test_PulseLib_StorageComponents']:
                binary = runtimes['baseline']/target
                assert binary.is_file() and os.access(binary,os.X_OK)
            write(output/'closed-baseline-adoption.json',dict(original_attempt=str(previous_output),
                original_failure=file_record(previous_output/'failure.json'),
                original_completed_compile=file_record(previous_output/'baseline-build-result.json'),
                preserved_binaries={name:file_record(runtimes['baseline']/name)
                    for name in ['NeuroModelerConsole','Test_PulseLib_StorageComponents']},
                baseline_compiler_will_not_be_rerun=True))
        registry = Reservations.open_existing(base/'resource-reservations.sqlite3')
        policy = registry.inspect()
        assert policy['reserved']['slots'] == 0
        demands = dict(slots=1,memory_bytes=q['reserved_memory_bytes'],disk_bytes=q['maximum_root_new_bytes'])
        assert all(demands[k] <= policy['capacity'][k] for k in demands)
        used_root,_ = usage()
        assert shutil.disk_usage(base).free >= q['minimum_root_free_bytes']+max(0,q['maximum_root_new_bytes']-used_root)
        assert shutil.disk_usage(data).free >= q['minimum_data_free_bytes']+q['maximum_data_new_bytes']
        resources = [dict(path=str(p),access=a) for p,a in [(controls,'read'),(output,'write'),
            (packets,'read'),(Path(q['actor']),'read'),(Path(q['gtest_source']),'read'),
            *[(p,'write') for p in [*sources.values(),*runtimes.values()]]]]
        if resume is not None:
            resources += [dict(path=str(p),access='read') for p in [previous_controls,previous_output]]
        lease = registry.reserve(q['job_id'],resources,ttl_seconds=25200,demands=demands)
        if volume_database.exists():
            volume_registry = Reservations.open_existing(volume_database)
        else:
            volume_registry = Reservations(volume_database,capacity={'disk_bytes':q['volume_capacity_bytes']},disk_root=data)
        assert volume_registry.schema == '4' and volume_registry.disk_root == data
        assert volume_registry.capacity == {'disk_bytes':q['volume_capacity_bytes']}
        volume_lease = volume_registry.reserve(q['job_id'],[
            dict(path=str(cache),access='write'),dict(path=str(packets),access='read')],
            ttl_seconds=25200,demands={'disk_bytes':q['maximum_data_new_bytes']})
        write(output/'reservation.json',dict(worker=lease,external_disk=volume_lease,
            external_ledger=str(volume_database),explicit_separate_filesystems=True))
        if resume is None:
            cache.mkdir();(cache/'tmp').mkdir()
        else:
            assert (cache/'tmp').is_dir()
        thread = threading.Thread(target=watch,daemon=True);thread.start()
        closures = {};namespaces = {}
        for variant in ['baseline','candidate']:
            sdk = sources[variant]
            if resume is None:
                progress('restore_source',variant=variant)
                for role in declaration['variants'][variant]:
                    relative = role['relative']
                    repository = sdk if relative == 'root' else sdk/relative
                    restore(repository,role['projection'])
                    guard()
            closures[variant] = source_closure(sdk)
            namespaces[variant] = namespace(sdk)
            if resume is not None:
                assert closures[variant] == load(previous_output/(variant+'-source-closure.json'))
                assert namespaces[variant] == load(previous_output/(variant+'-source-namespace.json'))
            write(output/(variant+'-source-closure.json'),closures[variant])
            write(output/(variant+'-source-namespace.json'),namespaces[variant])
        for variant in ['baseline','candidate']:
            sdk = sources[variant];build = cache/('build-'+variant);runtime = runtimes[variant]
            progress('configure',variant=variant)
            options = [q['cmake'],'-S',str(sdk),'-B',str(build),'-G','Ninja',
                '-DCMAKE_MAKE_PROGRAM='+q['ninja'],'-DCMAKE_CXX_COMPILER='+q['compiler'],
                '-DCMAKE_BUILD_TYPE=Release','-DNMSDK_BUILD_PARALLEL_JOBS=2',
                '-DNMSDK_DEPLOY_ROOT='+str(runtime),'-DNMSDK_RESOURCE_ROOT='+str(sdk/'Bin'),
                '-DBUILD_TESTING=ON','-DQT_MAJOR=5',
                '-DQt5_DIR=/usr/lib/x86_64-linux-gnu/cmake/Qt5',
                '-DFETCHCONTENT_SOURCE_DIR_GOOGLETEST='+q['gtest_source'],
                '-DFETCHCONTENT_UPDATES_DISCONNECTED=ON','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
                '-DNMSDK_FORCE_QT_FROM_VCPKG=OFF','-DNO_MOTION_CONTROL=ON',
                '-DRDK_LLM_BUILD_EMBEDDED=OFF','-DRDK_UNICODE_RUN=OFF']
            options += ['-DRDK_USE_'+name+'=OFF' for name in ['CUDA','DARKNET','LLM','MATLAB','ODESOLVER','OPENCV','PYTHON','SQL','TENSORFLOW']]
            if resume is not None and variant == 'baseline':
                progress('adopt_closed_baseline',variant=variant)
            else:
                command(variant+'-configure',options,1800)
                progress('build',variant=variant)
                command(variant+'-build',[q['cmake'],'--build',str(build),'--target',
                        'NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','2'],10800)
            offload_archives(runtime,variant)
            assert source_closure(sdk) == closures[variant] and namespace(sdk) == namespaces[variant]
            for target in ['NeuroModelerConsole','Test_PulseLib_StorageComponents']:
                assert (runtime/target).is_file() and os.access(runtime/target,os.X_OK)
                record = snapshot(sdk,runtime/target,runtime/'NeuroModelerConsole.ini',build/'CMakeCache.txt')
                write(output/(variant+'-'+target+'-runtime.json'),record)
            write(output/(variant+'-build-proof.json'),dict(source_closure_unchanged=True,
                physical_namespace_unchanged=True,source_files=len(namespaces[variant]),
                compiled_full_library_and_real_component_fixture=True,native_component_tests_not_yet_executed=True,
                scientific_worker_admitted=False))
        assert _source_snapshot(Path(q['actor']),q['actor_commit']) == before_actor
        assert namespace(Path(q['gtest_source'])) == before_framework
        write(output/'terminal.json',dict(execution='completed',validity='valid',
            full_native_SDK_variants_built=2,source_profiles_exact_and_immutable=True,
            native_component_tests_executed=False,scientific_worker_admitted=False,new_Train=False))
    except BaseException as error:
        write(output/'failure.json',dict(error=str(error),traceback=traceback.format_exc(),monitor_errors=errors,scientific_verdict=None))
        raise
    finally:
        stop.set()
        if thread is not None:
            thread.join(timeout=15)
        # Containing unit owns every compiler child. Do not release a lease
        # after a timeout while an unobserved compiler can still be running.
        own = Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
        pids = (Path('/sys/fs/cgroup')/own.lstrip('/')/'cgroup.procs').read_text().split()
        if set(map(int,pids)) == {os.getpid()}:
            if volume_lease is not None:
                volume_registry.release(volume_lease['token'],note='SDK disk2 writes and all synchronous compiler children closed')
            if lease is not None:
                registry.release(lease['token'],note='SDK source preparation and all synchronous compiler children closed')
        sys.stdout,sys.stderr = saved_stdout,saved_stderr
        log.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controls',required=True)
    args = parser.parse_args()
    run(args.controls)


if __name__ == '__main__':
    main()
