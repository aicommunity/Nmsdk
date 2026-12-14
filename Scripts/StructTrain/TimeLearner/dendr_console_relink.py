"""Recompile one Console translation unit against unchanged closed SDK objects.

Every other physical input and every retained object/library is hashed before
and after. The old source, cache and runtime are read-only. This is a new
executable with explicit mixed build provenance, not a mutation of a live SDK.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time
import traceback

BASE = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
HOST = Path('/media/user/Data/TimeLearnerRefactor')
PRIMARY = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
GIB = 1024**3
UNIT_SOURCE = 'App/NeuroModelerConsole/TimeLearnerProbeJob.cpp'
NEW_HEADER = 'App/NeuroModelerConsole/TimeLearnerPostRestoreJob.h'


def write(path, value):
    with Path(path).open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = Path(controls).resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    assert sys.platform == 'linux' and controls.parent == BASE/'controls'
    assert q['kind'] == 'dendr_timelearner2_console_relink' and q['schema_version'] == 1
    assert q['job_id'] == controls.name and q['unit'] == 'dendr-timelearner2-'+controls.name
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    group = Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2]
    assert group.endswith('/'+q['unit']+'.service')
    old_sdk = BASE/'sdk/m40-sdk-20261207-a4'; old_cache = BASE/'build-cache/m40-sdk-20261207-a4'
    old_runtime = BASE/'runtime/m40-sdk-20261207-a4'; old_output = BASE/'readbacks/m40-sdk-20261207-a4'
    terminal = json.loads((old_output/'terminal.json').read_bytes())
    assert terminal['execution'] == 'completed' and terminal['validity'] == 'valid' and terminal['source_unchanged']
    sys.dont_write_bytecode = True; sys.path.insert(0, str(old_sdk))
    from Scripts.StructTrain.TimeLearner.native_evidence import load, load_json, require
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record, snapshot
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.git_source_restore import restore_repository
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
    old_closure = source_closure(old_sdk)
    require(old_closure == load(old_output/'source-before.json'), 'relink_old_source_changed')
    packets = Path(q['packet_root']).resolve(strict=True); require(packets.parent == PRIMARY/'incoming', 'relink_packet_scope')
    require(file_record(packets/'source-declaration.json')['sha256'] == q['source_declaration_sha256'], 'relink_declaration_changed')
    declaration = load(packets/'source-declaration.json'); rows = declaration['repositories']
    require(len(rows) == 8 and {r['relative'] for r in rows} == set(old_closure), 'relink_repository_coverage')
    for row in rows:
        if row['relative'] != 'root':require(row['projection']['commit'] == old_closure[row['relative']]['head'], 'relink_library_source_changed')
    output = BASE/'readbacks'/q['job_id']; sdk = BASE/'sdk'/q['job_id']
    cache = BASE/'build-cache'/q['job_id']; runtime = BASE/'runtime'/q['job_id']
    require(all(not p.exists() for p in (output, sdk, cache, runtime)), 'relink_new_outputs')
    require(shutil.disk_usage(BASE).free >= 67*GIB, 'relink_initial_space')
    output.mkdir(); registry = Reservations.open_existing(HOST/'resource-reservations.sqlite3'); lease = None
    def namespace(root):
        values = {}
        for folder, dirs, files in os.walk(root):
            dirs[:] = [n for n in dirs if n != '.git']
            for name in files:
                if name == '.git':continue
                p = Path(folder)/name; require(not p.is_symlink(), 'relink_source_alias')
                r = file_record(p); values[p.relative_to(root).as_posix()] = dict(bytes=r['size'], sha256=r['sha256'])
        return values
    def compiled_namespace(values):
        return {k:v for k,v in values.items() if not k.startswith(('Docs/', 'Scripts/')) and k != 'AGENTS.md'}
    def command(name, args, cwd, timeout):
        require(shutil.disk_usage(BASE).free >= 64*GIB, 'relink_disk_floor')
        registry.heartbeat(lease['token'], ttl_seconds=3600)
        write(output/(name+'-command.json'), dict(arguments=args, cwd=str(cwd)))
        with (output/(name+'-stdout.log')).open('xb') as stdout, (output/(name+'-stderr.log')).open('xb') as stderr:
            r = subprocess.run(args, cwd=cwd, stdout=stdout, stderr=stderr, timeout=timeout,
                env=dict(os.environ, GIT_NO_LAZY_FETCH='1', PYTHONDONTWRITEBYTECODE='1'))
        write(output/(name+'-result.json'), dict(returncode=r.returncode))
        require(r.returncode == 0, 'relink_'+name+'_failed')
    try:
        lease = registry.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access=a) for p,a in
            ((controls, 'read'), (packets, 'read'), (old_sdk, 'read'), (old_cache, 'read'), (old_runtime, 'read'),
             (old_output, 'read'), (output, 'write'), (sdk, 'write'), (cache, 'write'), (runtime, 'write'))],
            ttl_seconds=3600, demands=dict(slots=1, memory_bytes=4*GIB, disk_bytes=3*GIB))
        write(output/'reservation.json', lease); cache.mkdir(); runtime.mkdir()
        old_namespace = namespace(old_sdk)
        require(old_namespace == load(old_output/'source-namespace-before.json'), 'relink_old_namespace_changed')
        for row in rows:restore_repository(sdk if row['relative'] == 'root' else sdk/row['relative'], row['projection'], packets)
        new_closure = source_closure(sdk); new_namespace = namespace(sdk)
        a, b = compiled_namespace(old_namespace), compiled_namespace(new_namespace)
        differences = {k for k in set(a)|set(b) if a.get(k) != b.get(k)}
        require(differences == {UNIT_SOURCE, NEW_HEADER}, 'relink_undeclared_physical_source_change')
        write(output/'source-before.json', new_closure); write(output/'source-namespace-before.json', new_namespace)
        recipes_path = old_cache/'compile_commands.json'; link_path = old_cache/'App/NeuroModelerConsole/CMakeFiles/NeuroModelerConsole.dir/link.txt'
        recipes_record, link_record = file_record(recipes_path), file_record(link_path)
        recipes = load_json(recipes_path); matches = [r for r in recipes if r['file'] == str(old_sdk/UNIT_SOURCE)]
        require(len(matches) == 1, 'relink_ambiguous_compile_recipe'); recipe = matches[0]; args = shlex.split(recipe['command'])
        require('-o' in args and '-MF' not in args and '-MD' not in args and '-MMD' not in args, 'relink_compile_side_effects')
        args = [v.replace(str(old_sdk), str(sdk)) for v in args]; args[args.index('-o')+1] = str(cache/'probe-job.o')
        link = shlex.split(link_path.read_text()); cwd = old_cache/'App/NeuroModelerConsole'; reused = {}; replacement = 0
        for i, value in enumerate(link):
            if value.endswith(('.o', '.a')):
                p = Path(value); p = (cwd/p).resolve(strict=True) if not p.is_absolute() else p.resolve(strict=True)
                require(p.is_relative_to(old_cache) or p.is_relative_to(old_runtime), 'relink_foreign_object_or_library')
                if value.endswith('/TimeLearnerProbeJob.cpp.o'):
                    link[i] = str(cache/'probe-job.o'); replacement += 1
                else:reused[str(p)] = file_record(p); link[i] = str(p)
        require(replacement == 1 and sum(p.endswith('.a') for p in reused) >= 7, 'relink_closed_input_set')
        write(output/'reused-closed-objects.json', reused)
        compiler = file_record(Path(args[0])); require(compiler == file_record(Path(link[0])), 'relink_compiler_mismatch')
        command('compile', args, Path(recipe['directory']), 600)
        link[link.index('-o')+1] = str(runtime/'NeuroModelerConsole'); command('link', link, cwd, 300)
        ini = old_runtime/'NeuroModelerConsole.ini'; ini_record = file_record(ini)
        with (runtime/ini.name).open('xb') as f:f.write(ini.read_bytes().replace(str(old_sdk).encode(), str(sdk).encode()).replace(str(old_runtime).encode(), str(runtime).encode()))
        cache_record = file_record(old_cache/'CMakeCache.txt')
        (cache/'CMakeCache.txt').write_text((old_cache/'CMakeCache.txt').read_text().replace(str(old_sdk), str(sdk)).replace(str(old_runtime), str(runtime)).replace(str(old_cache), str(cache)))
        require(source_closure(old_sdk) == old_closure and namespace(old_sdk) == old_namespace, 'relink_old_inputs_changed')
        require(source_closure(sdk) == new_closure and namespace(sdk) == new_namespace, 'relink_new_source_changed')
        require({p:file_record(Path(p)) for p in reused} == reused and file_record(ini) == ini_record and
            file_record(recipes_path) == recipes_record and file_record(link_path) == link_record and
            file_record(old_cache/'CMakeCache.txt') == cache_record and file_record(Path(args[0])) == compiler, 'relink_readonly_build_inputs_changed')
        require(sum(_allocated_output_bytes(p) for p in (output, sdk, cache, runtime)) <= 3*GIB, 'relink_local_ceiling')
        write(output/'NeuroModelerConsole-runtime.json', snapshot(sdk, runtime/'NeuroModelerConsole', runtime/ini.name, cache/'CMakeCache.txt'))
        write(output/'terminal.json', dict(kind='dendr_timelearner2_console_relink_result', schema_version=1,
            execution='completed', validity='valid', source_unchanged=True, reused_objects_and_libraries_exact=True,
            changed_translation_unit=UNIT_SOURCE, added_header=NEW_HEADER, reused_source_closure=old_closure,
            native_tests_executed=False, scientific_trains=0, scientific_verdict=None))
    except BaseException as error:
        write(output/'failure.json', dict(error=str(error), traceback=traceback.format_exc(), scientific_verdict=None)); raise
    finally:
        members = Path('/sys/fs/cgroup')/group.lstrip('/')/'cgroup.procs'
        if lease and set(map(int, members.read_text().split())) == {os.getpid()}:
            registry.release(lease['token'], note='Single Console TU compiler and linker closed; old inputs unchanged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
