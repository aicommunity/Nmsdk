"""Deliver genuine closed436 configuration bytes; no authoring or models.

Both35k inventories are verified in a bounded worker. ZIP is transport for
source/config publication, never an experiment result or runtime admission.
"""
import ast
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import subprocess
import sys
import traceback
import zipfile

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-config445-source-01'
OWNER = C/'p7-config445-owner-01'
OUT = D/'Reviews/p7-config445-export-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
MIB, GIB = 1024**2, 1024**3


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=MIB):
    assert record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')}
    return read(ref['path'],maximum)


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    for package in own['packs']:
        path = OWN/package['name'];assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name'];assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py':ast.parse(path.read_bytes(),filename=str(path))
    assert Path(__file__).read_bytes() == git(GIT,CACHE,'show',own['root_commit']+':'+own['workspace_path'])
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p = read(OWN/'protocol.json')
    assert p['kind'] == 'axone_closed436_configuration_delivery' and p['schema_version'] == 1
    assert p['models_allowed'] is p['compiler_allowed'] is p['configuration_generation_allowed'] is False
    assert p['files'] == 35602 and p['source_bytes'] == 128878126
    assert p['limits'] == dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600)
    return own,p


def closed(publication,kind):
    value = bound(publication)
    assert value['kind'] == kind and value['complete'] and value['compiler_executed'] is value['models_executed'] is False
    assert value['scientific_P7_admitted'] is False
    owner = bound(value['owner']);proof = bound(value['verification'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and owner['verification'] == value['verification']
    assert proof['finished'] and proof['complete']
    return value,owner,proof


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,
        original_authoring_or_derivative_repeated=False,scientific_P7_admitted=False,publication_to_Git_still_required=True)
    try:
        own,p = declaration();before = source_closure(SDK)
        original,source_owner,source_proof = closed(p['source434'],'axone_closed_full_P7_authoring_publication')
        publication,owner,proof = closed(p['derivative436'],'axone_closed_full_P7_compute_derivative_publication')
        assert source_owner['owned_job']['process_times']['creation_filetime'] == '134412908101491643'
        assert owner['owned_job']['process_times']['creation_filetime'] == '134412926792698956'
        assert proof['source_authoring_publication'] == p['source434'] and proof['source_authoring_route'] == 'closed434-source02'
        assert proof['full35601_source_files_read_back'] and proof['source_authoring_projection_unchanged']
        assert proof['scientific_files_unchanged'] == 33858 and proof['scientific_conditions_unchanged'] == 16740
        assert proof['parent_bindings_unchanged'] == 310 and proof['partial_numeric_parents'] == 10 and proof['p6_full_numeric_completion'] is False
        output = proof['output'];assert output['configuration_files'] == p['files'] and output['configuration_source_bytes'] == p['source_bytes']
        assert output['projection_directory'] == r'C:\Projects\axp7-compute436-01'
        inventory = bound(output['inventory'],32*MIB)
        assert inventory['kind'] == 'axone_full_P7_compute_derivative_projection' and inventory['schema_version'] == 2
        assert inventory['source_authoring_publication'] == p['source434'] and inventory['source_authoring_route'] == 'closed434-source02'
        refs = inventory['files'];assert len(refs) == inventory['configuration_files'] == p['files']
        assert sum(ref['bytes'] for ref in refs.values()) == inventory['source_bytes'] == p['source_bytes']
        root = Path(output['projection_directory']);assert root.is_dir() and not root.is_symlink() and not root.is_junction()
        def member(name):
            assert type(name) is str and name.startswith(BASE) and '\\' not in name and ':' not in name
            relative = PurePosixPath(name);assert not relative.is_absolute() and '..' not in relative.parts
            path = root.joinpath(*relative.parts)
            for item in (path,*path.parents):
                assert not item.is_symlink() and not item.is_junction()
                if item == root:break
            assert path.is_file() and 0 < path.stat().st_size <= MIB
            return path
        actual = set()
        for path in root.rglob('*'):
            assert not path.is_symlink() and not path.is_junction()
            if path.is_file():actual.add(path.relative_to(root).as_posix())
        assert actual == set(refs)
        assert shutil.disk_usage(D).free >= 64*GIB+256*MIB
        archive = OUT/'p7-full35602-configs.zip'
        with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=False) as transport:
            for i,(name,ref) in enumerate(sorted(refs.items())):
                path = member(name);assert record(path) == ref
                transport.write(path,arcname=name)
                assert archive.stat().st_size <= 256*MIB
                if i % 1000 == 0:assert shutil.disk_usage(D).free >= 64*GIB
        assert 0 < archive.stat().st_size <= 256*MIB
        # Verify the complete transport, including each decompressed source blob.
        import hashlib
        with zipfile.ZipFile(archive,'r') as transport:
            names = transport.namelist();assert len(names) == len(set(names)) == len(refs) and set(names) == set(refs)
            for name in names:
                info = transport.getinfo(name);assert not info.is_dir() and info.file_size == refs[name]['bytes'] <= MIB
                raw = transport.read(name);assert dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) == refs[name]
        for name,ref in refs.items():assert record(member(name)) == ref
        assert source_closure(SDK) == before
        assert bound(p['source434']) == original and bound(p['derivative436']) == publication
        assert bound(publication['owner']) == owner and bound(publication['verification']) == proof
        state.update(complete=True,producer_root=own['root_commit'],source434=p['source434'],derivative436=p['derivative436'],
            zip=dict(path=str(archive),**record(archive)),source_inventory=output['inventory'],configuration_files=len(refs),
            configuration_source_bytes=p['source_bytes'],all_source_and_zip_members_read_back=True,base_sdk_unchanged=True,
            scientific_conditions=16740,groups=1674,parent_bindings=310,partial_numeric_parents=10,
            original_source_projection_unchanged=True,source_filenames_and_bytes_unchanged=True,
            maximum_relative_path_chars=max(len(name) for name in refs))
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'p7-config445-job-01',**read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
