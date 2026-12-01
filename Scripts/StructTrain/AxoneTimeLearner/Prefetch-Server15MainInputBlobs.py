"""Fetch the exact 786 small input blobs in one request, without changing refs."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
PREFIX = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
INPUT = PREFIX+'P4/main-matrix-inputs-v1/'
CORPUS = PREFIX+'P6/main-inputs-v1/'


def command(repo, *args, payload=None):
    p = subprocess.run([GIT, '-C', str(repo), *args], input=payload, capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr.decode('utf-8', errors='replace'))
    return p.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit', required=True); parser.add_argument('--output', required=True, type=Path)
    a = parser.parse_args(); assert socket.gethostname().upper() == 'AQUA3060'
    assert re.fullmatch('[0-9a-f]{40}', a.root_commit)
    out = a.output.resolve(); assert out.is_relative_to(CONTROL) and not out.exists()
    row = command(ROOT, 'ls-tree', a.root_commit, 'Bin').decode().split()
    assert row[0:2] == ['160000', 'commit'] and row[3] == 'Bin'
    commit, repo = row[2], ROOT/'Bin'
    status = command(repo, 'status', '--porcelain', '--untracked-files=all')
    references = command(repo, 'for-each-ref', '--format=%(refname) %(objectname)')
    head = command(repo, 'rev-parse', 'HEAD')
    raw = command(repo, 'show', commit+':'+INPUT+'manifest.json')
    manifest = json.loads(raw)
    expected = {r['workspace_path'][4:]: r['canonical_lf_bytes'] for r in manifest['cases']+manifest['corpora']}
    expected[INPUT+'manifest.json'] = len(raw)
    assert len(expected) == 786 and sum(expected.values()) <= 8*1024**2 and max(expected.values()) <= 1024**2
    trees = command(repo, 'ls-tree', '-r', commit, '--', INPUT, CORPUS).decode().splitlines()
    blobs = {}
    for line in trees:
        match = re.fullmatch(r'100644 blob ([0-9a-f]{40})\t(.+)', line)
        assert match and match[2] in expected
        blobs[match[2]] = match[1]
    assert set(blobs) == set(expected)
    # Explicit blob wants, as used by Git's own promisor fetch. Disable ref,
    # FETCH_HEAD and automatic-maintenance writes; readers can keep using the
    # immutable object store while the new packs are atomically published.
    wants = sorted(set(blobs.values()))
    command(repo, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        '-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '--quiet', '--no-tags',
        '--no-write-fetch-head', '--no-auto-maintenance', '--recurse-submodules=no',
        '--filter=blob:none', 'origin', '--stdin', payload=('\n'.join(wants)+'\n').encode('ascii'))
    info = command(repo, 'cat-file', '--batch-check=%(objectname) %(objecttype) %(objectsize)',
        payload=('\n'.join(wants)+'\n').encode('ascii')).decode().splitlines()
    sizes = {}
    for line in info:
        fields = line.split(); assert len(fields) == 3 and fields[1] == 'blob'
        sizes[fields[0]] = int(fields[2])
    assert set(sizes) == set(wants) and all(sizes[oid] == expected[name] for name, oid in blobs.items())
    assert command(repo, 'rev-parse', 'HEAD') == head
    assert command(repo, 'for-each-ref', '--format=%(refname) %(objectname)') == references
    assert command(repo, 'status', '--porcelain', '--untracked-files=all') == status
    result = {'kind': 'axone_main_input_blob_prefetch', 'schema_version': 1, 'complete': True,
        'root_commit': a.root_commit, 'bin_commit': commit, 'selected_files': len(blobs),
        'unique_blob_wants': len(wants), 'declared_canonical_lf_bytes': sum(expected.values()),
        'blob_selection_sha256': hashlib.sha256(json.dumps(blobs, sort_keys=True).encode()).hexdigest(),
        'refs_head_and_worktree_unchanged': True, 'models_executed': False, 'native_build_started': False,
        'all_selected_blob_types_and_sizes_verified': True,
        'producer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
