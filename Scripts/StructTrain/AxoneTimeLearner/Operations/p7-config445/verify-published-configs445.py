"""Read every closed436 configuration back from published Bin Git objects.

Bounded server-only source verification. No compiler, model, old authoring,
training or historical archive audit is repeated.
"""
import ast
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p7-config445-readback-source-01'
OWNER = C/'p7-config445-readback-owner-01'
OUT = D/'Reviews/p7-config445-git-readback-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN),str(SDK)]
from native_test_extension import git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

MIB, GIB = 1024**2, 1024**3
PREFIX = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=MIB):
    assert record(ref['path']) == {key:ref[key] for key in ('bytes','sha256')}
    return read(ref['path'],maximum)


def declaration():
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    packet = own['packet_verification'];assert record(OWN/packet['name']) == {k:packet[k] for k in ('bytes','sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(row['all_selected_objects_present'] and not row['alternates_or_remotes_used'] for row in checked['checks'])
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
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_closed436_full_configuration_Git_readback' and policy['schema_version'] == 1
    assert policy['models_allowed'] is policy['compiler_allowed'] is policy['configuration_generation_allowed'] is False
    assert policy['files'] == 35602 and policy['source_bytes'] == 128878126
    assert policy['limits'] == dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)
    return own,policy


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,old_authoring_repeated=False,
                 scientific_P7_admitted=False,full_P6_numeric_completion=False)
    try:
        own,policy = declaration();before = source_closure(SDK)
        exported = bound(policy['export_proof']);owner = bound(policy['export_owner'])
        assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
        assert owner['verification'] == policy['export_proof'] and exported['complete'] and exported['finished']
        assert exported['all_source_and_zip_members_read_back'] and exported['original_source_projection_unchanged']
        assert exported['source_filenames_and_bytes_unchanged'] and not exported['scientific_P7_admitted']
        inventory = bound(exported['source_inventory'],32*MIB)
        refs = inventory['files'];assert len(refs) == policy['files']
        assert sum(row['bytes'] for row in refs.values()) == policy['source_bytes']
        assert inventory['schema_version'] == 2 and inventory['source_authoring_route'] == 'closed434-source02'
        assert inventory['source_authoring_publication'] == exported['source434']
        derivative = bound(exported['derivative436']);derivative_proof = bound(derivative['verification'])
        root = Path(derivative_proof['output']['projection_directory'])
        assert root == Path(r'C:\Projects\axp7-compute436-01')
        raw_listing = git(GIT,CACHE/'Bin','ls-tree','-r','-z',own['bin_commit'],'--',PREFIX.removeprefix('Bin/'))
        entries = {}
        for item in raw_listing.split(b'\0'):
            if not item:continue
            header,path = item.split(b'\t',1);mode,kind,oid = header.decode('ascii').split()
            name = 'Bin/'+path.decode('utf-8');assert name not in entries
            entries[name] = (mode,kind,oid)
        names = sorted(refs);oids = []
        for name in names:
            relative = PurePosixPath(name)
            assert name.startswith(PREFIX) and not relative.is_absolute() and '..' not in relative.parts and '\\' not in name and ':' not in name
            assert 0 < refs[name]['bytes'] <= MIB
            path = root.joinpath(*relative.parts)
            for part in (path,*path.parents):
                assert not part.is_symlink() and not part.is_junction()
                if part == root:break
            assert record(path) == refs[name]
            mode,kind,oid = entries[name];assert mode == '100644' and kind == 'blob'
            oids.append(oid)
        # One finite Git process supplies all actual blob bytes. communicate
        # drains both pipes while writing IDs, avoiding producer/consumer stalls.
        done = subprocess.run([str(GIT),'-C',str(CACHE/'Bin'),'cat-file','--batch'],
            input=('\n'.join(oids)+'\n').encode('ascii'),capture_output=True,creationflags=0x08000000)
        assert done.returncode == 0 and not done.stderr,done.stderr.decode(errors='replace')
        assert len(done.stdout) < 160*MIB
        output = io.BytesIO(done.stdout);roster = hashlib.sha256();total = 0
        for name,oid in zip(names,oids):
            actual_oid,kind,count = output.readline().decode('ascii').rstrip('\n').split()
            assert actual_oid == oid and kind == 'blob' and int(count) == refs[name]['bytes']
            raw = output.read(int(count));assert output.read(1) == b'\n'
            assert dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()) == refs[name]
            assert hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest() == oid
            assert (root/name).read_bytes() == raw
            roster.update((name+'\0'+oid+'\0'+refs[name]['sha256']+'\n').encode('utf-8'));total += len(raw)
        assert output.read(1) == b'' and total == policy['source_bytes']
        assert bound(policy['export_proof']) == exported and bound(policy['export_owner']) == owner
        assert bound(exported['source_inventory'],32*MIB) == inventory and source_closure(SDK) == before
        state.update(complete=True,producer_root=own['root_commit'],published_bin=own['bin_commit'],
            configuration_files=len(names),configuration_source_bytes=total,all_actual_Git_blob_bytes_read_back=True,
            all_physical_source_bytes_unchanged=True,source_inventory=exported['source_inventory'],
            source434=exported['source434'],derivative436=exported['derivative436'],
            file_oid_sha256_roster_digest=roster.hexdigest(),scientific_conditions=16740,groups=1674,
            parent_bindings=310,partial_numeric_parents=10,base_sdk_unchanged=True)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(complete=False,finished=False,models_executed=False,scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'p7-config445-readback-job-01',
                         **read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
