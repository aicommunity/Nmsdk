"""Restore an explicitly selected Git projection without network fallback."""
from pathlib import Path, PurePosixPath
import hashlib
import os
import re
import subprocess


def selected(name, prefixes):
    return any(name.startswith(p) if p.endswith('/') else name == p for p in prefixes)


def restore_repository(repository, projection, packet_root, *, git_command=None):
    repository, packets = Path(repository), Path(packet_root).resolve(strict=True)
    if projection.get('kind') != 'timelearner_git_source_projection' or projection.get('schema_version') != 1:
        raise ValueError('source_restore_projection_schema')
    revision = projection.get('commit')
    if not isinstance(revision, str) or not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('source_restore_commit')
    prefixes = projection.get('prefixes')
    if not isinstance(prefixes, list) or not prefixes:
        raise ValueError('source_restore_prefixes')
    for prefix in prefixes:
        p = prefix.removesuffix('/') if isinstance(prefix, str) else ''
        if not p or str(PurePosixPath(p)) != p or p.startswith('/') or '\\' in p or '..' in p.split('/') or any(c in p for c in '\r\n\0'):
            raise ValueError('source_restore_unsafe_prefix')
    name = projection['pack'].get('path')
    if not isinstance(name, str) or PurePosixPath(name).name != name or '\\' in name:
        raise ValueError('source_restore_packet_name')
    packet = packets/name
    if packet.is_symlink() or packet.resolve(strict=True).parent != packets:
        raise ValueError('source_restore_packet_alias')
    raw = packet.read_bytes()
    if (len(raw), hashlib.sha256(raw).hexdigest()) != (projection['pack']['bytes'], projection['pack']['sha256']):
        raise ValueError('source_restore_packet_changed')
    if not repository.is_absolute() or repository.is_symlink() or repository.resolve() != repository:
        raise ValueError('source_restore_repository_alias')
    if repository.exists() and any(repository.iterdir()):
        raise ValueError('source_restore_repository_not_empty')
    repository.mkdir(parents=True, exist_ok=True)
    if git_command is None:
        def git_command(directory, *args, raw=None):
            r = subprocess.run(['git', '-C', str(directory), '-c', 'core.autocrlf=false',
                '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', *args], input=raw,
                capture_output=True, timeout=300,
                env={**os.environ, 'GIT_NO_LAZY_FETCH':'1', 'GIT_OPTIONAL_LOCKS':'0'})
            if r.returncode:
                raise RuntimeError('source_restore_git_failed:'+r.stderr.decode(errors='replace')[-2000:])
            return r.stdout
    git = lambda *args, **kw: git_command(repository, *args, **kw)
    git('init', '--quiet')
    git('index-pack', '--stdin', '--promisor', raw=raw)
    (repository/'.git/shallow').write_bytes((revision+'\n').encode())
    for arguments in [('config','core.repositoryformatversion','1'),
        ('config','extensions.partialClone','source-projection'),
        ('config','remote.source-projection.promisor','true'),
        ('config','remote.source-projection.url','file:///nonexistent-offline-SDK-projection'),
        ('config','core.autocrlf','false'), ('config','gc.auto','0'),
        ('config','maintenance.auto','false'), ('sparse-checkout','init','--no-cone')]:
        git(*arguments)
    # A full SDK can contain thousands of selected prefixes, exceeding Windows'
    # CreateProcess command-line limit. Keep the exact ordered patterns in stdin.
    patterns=('!/*\n'+''.join('/'+p+'\n' for p in prefixes)).encode('utf-8')
    git('sparse-checkout','set','--no-cone','--stdin',raw=patterns)
    git('-c','submodule.recurse=false','checkout','--detach',revision)
    if Path(git('rev-parse','--show-toplevel').decode().strip()).resolve() != repository:
        raise ValueError('source_restore_repository_root_mismatch')
    actual = {}
    for name, row in projection['inventory'].items():
        if not selected(name, prefixes):
            continue
        p = repository/name
        if not p.is_file() or p.is_symlink() or not p.resolve(strict=True).is_relative_to(repository):
            raise ValueError('source_restore_selected_file_missing_or_alias:'+name)
        data = p.read_bytes()
        if (len(data), hashlib.sha256(data).hexdigest()) != (row['bytes'], row['sha256']):
            raise ValueError('source_restore_selected_file_changed:'+name)
        actual[name] = dict(bytes=len(data), sha256=row['sha256'])
    if len(actual) != projection['selected_files']:
        raise ValueError('source_restore_selection_incomplete')
    if git('status','--porcelain','--untracked-files=all','--ignore-submodules=all').strip():
        raise ValueError('source_restore_dirty_checkout')
    return dict(commit=revision, selected_files=len(actual), selected_bytes=sum(r['bytes']for r in actual.values()),
        pack_sha256=projection['pack']['sha256'], full_SDK_verified=False)
