"""Materialize and replay the fifty-condition declaration on .15, with no models."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import zipfile

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/36-all-span-local-rules'
GENERATOR = 'Scripts/StructTrain/AxoneTimeLearner/generate_all_span_local_m4_source.py'


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def git(repo, *args):
    env = dict(os.environ, GIT_CONFIG_COUNT='2', GIT_CONFIG_KEY_0='gc.auto', GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto', GIT_CONFIG_VALUE_1='false')
    p = subprocess.run([GIT, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-C', str(repo), *args],
                       capture_output=True, env=env)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace')[-2000:])
    return p.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit', required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); sys.dont_write_bytecode = True
    assert socket.gethostname().upper() == 'AQUA3060'
    assert len(a.root_commit) == 40 and all(c in '0123456789abcdef' for c in a.root_commit)
    out = a.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists(); out.mkdir()
    state = {'kind': 'axone_all_spans_local_m4_source_preparation', 'schema_version': 1,
             'complete': False, 'models_executed': False, 'native_build_started': False,
             'root_commit': a.root_commit, 'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        git(ROOT, 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        git(ROOT/'Bin', 'fetch', '--quiet', '--no-recurse-submodules', 'origin', BRANCH)
        bin_head = git(ROOT, 'ls-tree', a.root_commit, 'Bin').decode().split()[2]
        source = out/'source'; source.mkdir(); records = []

        def materialize(name):
            repo, head, relative = (ROOT/'Bin', bin_head, name[4:]) if name.startswith('Bin/') else (ROOT, a.root_commit, name)
            raw = git(repo, 'show', head+':'+relative)
            if name.endswith('.py'):
                ast.parse(raw, filename=name)
            path = source/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
            records.append({'workspace_path': name, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})

        materialize(GENERATOR)
        spec = importlib.util.spec_from_file_location('p5_all_spans_source', source/GENERATOR)
        gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
        for name in gen.inputs():
            materialize(name)
        first = gen.generate(source, out/'generated'); replay = gen.generate(source, out/'replay')
        assert first == replay and len(first) == 51
        manifest = json.loads(first[gen.OUTPUT+'/manifest.json'])
        rows = manifest['conditions']; assert len(rows) == 50
        coverage = {str(span): sum(row['span_ms'] == span for row in rows) for span in gen.SPANS}
        assert set(coverage.values()) == {10} and manifest['runtime_execution_allowed'] is False
        teacher_checks = []
        for span in gen.SPANS:
            values = [json.loads(first[row['workspace_path']]) for row in rows if row['span_ms'] == span]
            corpus = json.loads((source/(gen.BASE+'/P6/main-inputs-v1/span'+str(span)+'_f20000.json')).read_bytes())
            assert all(v['source_isi_s'] == corpus['target']['isi_s'] and
                       v['expected_source_ticks'] == corpus['target']['expected_source_ticks'] for v in values)
            assert len({tuple(v['initial_delay_ticks']) for v in values}) == 2
            teacher = values[0]['teacher_first_isi_s']; last = sum(values[0]['source_isi_s'])
            assert teacher > last and abs((teacher-last)-.004479167) <= 1e-15
            teacher_checks.append({'span_ms': span, 'last_input_s': last, 'teacher_first_isi_s': teacher,
                                   'offset_s': teacher-last})
        bundle = out/'all-spans-local-m4-source-v1.zip'
        with zipfile.ZipFile(bundle, 'x', zipfile.ZIP_DEFLATED) as z:
            for name in sorted(first):
                z.write(out/'generated'/name, name)
        state.update(complete=True, source_bin_commit=bin_head, source_records=records,
                     condition_count=50, coverage=coverage, replay_bytewise_equal=True,
                     teacher_timing_checks=teacher_checks, runtime_execution_allowed=False,
                     bundle={'path': str(bundle), 'bytes': bundle.stat().st_size,
                             'sha256': hashlib.sha256(bundle.read_bytes()).hexdigest()})
    except Exception as error:
        state.update(error=str(error), traceback=traceback.format_exc())
    (out/'result.json').write_bytes(encoded(state))
    print(json.dumps({k: v for k, v in state.items() if k not in ('traceback', 'source_records')}, ensure_ascii=False))
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
