"""Create a private Git source under the actual task user, then watch one Train."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import traceback
sys.dont_write_bytecode = True
c = Path(__file__).resolve().parent

def write(name, q):
    with (c / name).open('x', encoding='utf8') as f:
        json.dump(q, f, indent=2, allow_nan=False)
        f.write('\n')
try:
    bootstrap = json.loads((c / 'bootstrap.json').read_bytes())
    source = Path(bootstrap['source'])
    assert not source.exists() and source.parent.is_dir()
    proof = json.loads((c / 'source-projection.json').read_bytes())
    packet = (c / 'source.pack').read_bytes()
    assert (len(packet), hashlib.sha256(packet).hexdigest()) == (proof['pack']['bytes'], proof['pack']['sha256'])
    source.mkdir()
    env = {**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0', 'PYTHONDONTWRITEBYTECODE': '1'}

    def git(*args, data=None):
        r = subprocess.run(['git', '-C', str(source), *args], input=data, capture_output=True, env=env, creationflags=subprocess.CREATE_NO_WINDOW)
        assert r.returncode == 0, (args, r.stderr.decode(errors='replace')[-1500:])
        return r.stdout
    git('init', '-b', 'codex/frequency-followup-fr1698')
    git('config', 'core.autocrlf', 'false')
    git('config', 'gc.auto', '0')
    git('config', 'maintenance.auto', 'false')
    git('index-pack', '--stdin', data=packet)
    (source / '.git/shallow').write_text(proof['commit'] + '\n')
    git('config', 'extensions.partialClone', 'origin')
    git('config', 'remote.origin.promisor', 'true')
    git('config', 'core.sparseCheckout', 'true')
    git('config', 'core.sparseCheckoutCone', 'false')
    (source / '.git/info/sparse-checkout').write_text('/Scripts/\n/AGENTS.md\n/.gitattributes\n/.gitignore\n/.gitmodules\n')
    git('reset', '--hard', proof['commit'])
    assert not git('status', '--porcelain', '--untracked-files=all', '--ignore-submodules=all').strip()
    checked = 0
    for name, record in proof['inventory'].items():
        if name.startswith('Scripts/') or name == 'AGENTS.md':
            raw = (source / name).read_bytes()
            assert (len(raw), hashlib.sha256(raw).hexdigest()) == (record['bytes'], record['sha256'])
            checked += 1
    os.chdir(source)
    sys.path.insert(0, str(source))
    from Scripts.StructTrain.TimeLearner import windows_closed_frequency_recognition as followup
    from Scripts.StructTrain.TimeLearner.native_evidence import load
    from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel, live
    q = followup.validate_request(load(c / 'request.json'))
    binding = followup.validate_source_metadata(q, *[load(Path(q[k]['path'])) for k in ('matrix_request', 'source_job', 'source_native_owner', 'matrix_owner', 'runtime_manifest')])
    marker = followup._archive(q)
    job = load(Path(q['source_job']['path']))
    stimulus = load(Path(q['stimulus_source']['path']))
    assert len(stimulus['job']['trials']) == 8
    target = next((r for r in stimulus['job']['trials'] if r['label'] == 'target'))
    assert target['pattern_isi'] == job['configuration']['model']['initial_isi']
    api, kernel = _kernel()
    write('bootstrap-accepted.json', dict(source_commit=proof['commit'], source_files_verified=checked, archive_marker_verified=True, actual_frequency_job_verified=True, original_native_owner_live=live(api, kernel, load(Path(q['source_native_owner']['path']))), matrix_owner_live=live(api, kernel, load(Path(q['matrix_owner']['path']))), native_Test_started=False, scientific_verdict=None))
    followup.supervise(c / 'request.json')
except BaseException as error:
    write('bootstrap-failure.json', dict(error=str(error), traceback=traceback.format_exc(), no_automatic_retry=True, scientific_verdict=None))
    raise
