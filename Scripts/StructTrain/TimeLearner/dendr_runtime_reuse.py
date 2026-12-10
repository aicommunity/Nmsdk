"""Retain closed Console build bytes or deploy them; no compiler/model call."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys


def write(path, value):
    with path.open('x') as stream:json.dump(value, stream, indent=2); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True); q = json.loads((controls/'request.json').read_bytes())
    retain = q['schema_version'] == 1
    jump12 = q['schema_version'] == 3
    m40 = retain or q['schema_version'] == 4
    base = Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work') if m40 else Path('/home/user/dendr-timelearner2')
    host = Path('/home/user/timelearner-refactor') if jump12 else (Path('/media/user/Data/TimeLearnerRefactor') if m40 else Path('/home/user/Nmsdk-experiments'))
    assert q['kind'] == 'dendr_timelearner2_console_runtime_reuse' and q['schema_version'] in (1, 2, 3, 4)
    if jump12:assert q['worker_host'] == 'Jump12'
    if q['schema_version']==4:assert q['worker_host']=='M40'
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':', 2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    sdk = base/'sdk/historical-python-support-20261207-a1'; sys.dont_write_bytecode = True; sys.path.insert(0, str(sdk))
    helper = controls/'native_runtime_archive.py'
    assert hashlib.sha256(helper.read_bytes()).hexdigest() == q['archive_helper_sha256']
    full = 'Scripts.StructTrain.TimeLearner.native_runtime_archive'
    spec = importlib.util.spec_from_file_location(full, helper); archive = importlib.util.module_from_spec(spec)
    sys.modules[full] = archive; spec.loader.exec_module(archive)
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store, resolve
    from Scripts.StructTrain.TimeLearner.runtime import source_closure, file_record
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    from Scripts.StructTrain.TimeLearner.native_cli import inspect_native_cli
    primary = Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data')
    context = ArchiveContext(primary, 'dendr-timelearner2', q['archive_id'], q['storage_id'], 'primary'); context.checked()
    before = source_closure(sdk)
    assert before['root']['head'] == 'a71000211008276f358a3bc8c828976d164205f1'
    output = base/'readbacks'/q['job_id']; assert not output.exists(); output.mkdir()
    runtime = base/'runtime'/q['job_id']
    registry = Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3') if retain else None
    assert shutil.disk_usage(base).free >= (68 if m40 else 20)*1024**3
    lease = disk = None
    try:
        resources = [dict(path=str(p), access=a) for p,a in ((controls, 'read'), (sdk, 'read'), (output, 'write'))]
        if not retain:resources.append(dict(path=str(runtime), access='write'))
        lease = registry.reserve('dtl2-'+q['job_id'], resources, ttl_seconds=1800,
            demands=dict(slots=1, memory_bytes=3*1024**3, disk_bytes=4*1024**3))
        if retain:
            published = primary/'runs'/q['job_id']
            disk = volume.reserve('dtl2-'+q['job_id'], [dict(path=str(p), access='write') for p in
                (primary/'objects', published)], ttl_seconds=1800, demands=dict(disk_bytes=512*1024**2))
            assert shutil.disk_usage(primary).free >= (64*1024**3+512*1024**2)
        write(output/'reservations.json', dict(worker=lease, primary=disk))
        if retain:
            stage = Path(q['staging_root']).resolve(strict=True)
            assert stage.parent == primary/'incoming'
            for name, sha in q['staging_metadata'].items():
                assert '/' not in name and file_record(stage/name)['sha256'] == sha
            catalogue = archive.retain_transferred_console(stage/'NeuroModelerConsole-runtime.json',
                stage/'source-namespace-before.json', stage/'source-before.json', stage/'terminal.json',
                stage/'files', sdk, context, maximum_unique_bytes=128*1024**2)
            write(output/'runtime-catalogue.json', catalogue); reference = store(output/'runtime-catalogue.json', context)
            published.mkdir(); write_json_record(published/'catalogue.json.archive.json', reference, output_root=published)
            result = dict(kind='dendr_timelearner2_console_runtime_retained', schema_version=1,
                catalogue=reference, unique_bytes=catalogue['unique_bytes'], complete_source_namespace_verified=True,
                original_build_source=before, original_build_reobserved=False, no_recompilation=True,
                native_runtime_admitted=False, scientific_trains=0, native_model_calls=0)
        else:
            catalogue = json.loads(resolve(q['catalogue'], context).read_bytes())
            deployed = archive.deploy_variant(catalogue, 'baseline', sdk, runtime, context,
                executables=('NeuroModelerConsole',))['NeuroModelerConsole']
            write(output/'NeuroModelerConsole-runtime.json', deployed)
            cli = inspect_native_cli(deployed, ['preflight', 'probe', 'train']); write(output/'cli.json', cli)
            result = dict(kind='dendr_timelearner2_console_runtime_deployed', schema_version=1,
                catalogue=q['catalogue'], source_closure=before,
                original_executable_sha256=catalogue['manifests']['baseline/NeuroModelerConsole']['original']['executable']['sha256'],
                actual_executable=file_record(Path(deployed['executable']['path'])),
                runtime_fingerprint=deployed['runtime_fingerprint'], no_recompilation=True,
                native_runtime_admitted=False, actual_model_import_gate_pending=True,
                scientific_trains=0, native_model_calls=0)
        assert source_closure(sdk) == before
        write(output/'terminal.json', dict(execution='completed', validity='valid', **result))
    finally:
        if disk:volume.release(disk['token'], note='Retained exact transferred Console bytes and closed build sources')
        if lease:registry.release(lease['token'], note='Console runtime copy/deployment closed without model calculation')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls', type=Path)
    run(parser.parse_args().controls)
