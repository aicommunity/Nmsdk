"""Bounded format discovery of one byte-bound retained graph; no model import."""
import ast, hashlib, json, os, socket, subprocess, sys, traceback, zlib
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\3fad7436')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
M = C / 'axon-wiring281-discovery-source-01/source.json'
REVIEW = D / 'Reviews/axon-wiring281-discovery-01'
OWNER = C / 'axon-wiring281-discovery-owner-01'
BIN = 'dac86a070a17d1d320fab585c3715d84154b1b85'
CONFIG = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/main-axone-evaluation-v3/axone_span25_c1000pf_ns_canonical_b128.json'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def record(path):
    with Path(path).open('rb') as stream:
        return dict(bytes=Path(path).stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def small(path):
    assert Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args], creationflags=0x08000000)


def source():
    manifest = small(M)
    assert record(__file__) == manifest['entry_record']
    return manifest


def worker():
    state = dict(kind='axone_archived_wiring_format_discovery', finished=False, complete=False, models_executed=False,
                 training_repeated=False, source_archives_modified=False, scientific_training_attestation=False)
    REVIEW.mkdir(exist_ok=False)
    try:
        manifest = source()
        pack = C / manifest['pack']['name']
        assert record(pack) == {k: manifest['pack'][k] for k in ('bytes', 'sha256')}
        with pack.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE), 'index-pack', '--stdin'], stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
        code = git(CACHE, 'show', manifest['root_commit'] + ':' + manifest['workspace_path'])
        assert code == Path(__file__).read_bytes()
        ast.parse(code)
        assert git(CACHE, 'rev-parse', manifest['root_commit'] + ':Bin').decode().strip() == BIN
        configuration_raw = git(CACHE / 'Bin', 'show', BIN + ':' + CONFIG)
        configuration = json.loads(configuration_raw)
        ref = configuration['training_binding']['archive']
        path = (D / ref['data_relative_path']).resolve(strict=True)
        assert path.is_relative_to(D.resolve(strict=True)) and path.stat().st_size <= 1024**2
        stored = path.read_bytes()
        assert len(stored) == ref['stored_bytes'] and sha(stored) == ref['stored_sha256']
        assert ref['encoding'] == 'qt-qcompress-zlib-v1' and 0 < ref['raw_bytes'] <= 32*1024**2
        assert int.from_bytes(stored[:4], 'big') == ref['raw_bytes']
        decoder = zlib.decompressobj()
        raw = decoder.decompress(stored[4:], ref['raw_bytes'] + 1)
        assert decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
        assert len(raw) == ref['raw_bytes'] and sha(raw) == ref['raw_sha256']
        archive = json.loads(raw)
        assert archive['kind'] == 'axone_network_archive' and archive['schema_version'] == 1
        graph = archive['graph']
        model = graph['identity']['model']
        nodes = model['nodes']
        selected = [n for n in nodes if 'Segment1' in n.get('path', '')]
        state.update(complete=True, producer_root=manifest['root_commit'], bin_commit=BIN,
                     condition=dict(path=CONFIG, bytes=len(configuration_raw), sha256=sha(configuration_raw)),
                     archive_reference=ref, archive_keys=sorted(archive), graph_keys=sorted(graph), model_keys=sorted(model),
                     archive_bindings=archive['bindings'], nodes=len(nodes), bindings=len(model['bindings']),
                     node_samples=selected[:12], binding_samples=[b for b in model['bindings'] if 'Segment1' in str(b)][:16],
                     native_xml_prefix=graph['native_xml'][:4096], native_xml_bytes=len(graph['native_xml'].encode()),
                     class_definition_count=len(archive['class_definitions']),
                     source_still_equal=record(path) == dict(bytes=ref['stored_bytes'], sha256=ref['stored_sha256']))
        assert state['source_still_equal']
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(REVIEW / 'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:
        return worker()
    assert not sys.argv[1:]
    source()
    sys.path.insert(0, str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    OWNER.mkdir(exist_ok=False)
    state = dict(kind='axone_archived_wiring_discovery_owner', finished=False, complete=False, models_executed=False)
    save(OWNER / 'result.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'], output=D / 'Reviews/axon-wiring281-discovery-job-01',
                         memory_bytes=512*1024**2, maximum_processes=8, maximum_wall_seconds=600) as owned:
            job = owned.wait()
        state['owned_job'] = job
        state['verification'] = small(REVIEW / 'verification.json')
        assert job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
        assert job['all_processes_closed'] and not job['descendants_terminated'] and state['verification']['complete']
        state['complete'] = True
    except Exception:
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OWNER / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
