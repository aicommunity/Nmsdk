"""Retire individual verified archive members, never an unchecked directory tree.

Callers own process/lease admission and validate the retained package before calling
``retire_members``. Authored source, Git metadata and tracked working files remain
protected unless handled by a separate, reviewed source-history migration.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
from typing import Callable, Iterable, Mapping

SOURCE_SUFFIXES = frozenset({
    '.py', '.ps1', '.psm1', '.sh', '.bash', '.cmd', '.bat', '.js', '.mjs',
    '.r', '.rb', '.pl', '.lua', '.vbs', '.ipynb', '.tex', '.cpp', '.cc',
    '.c', '.h', '.hpp', '.cxx', '.hxx', '.cmake', '.pro', '.pri', '.qrc',
})


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def member_path(root: Path, relative: str, allowed_roots: Iterable[Path]) -> Path:
    """Reject traversal, aliases and reparse parents before any destructive call."""
    rel = PurePosixPath(relative)
    if not rel.parts or rel.is_absolute() or any(p in ('..', '.', '') or ':' in p
                                               or '\\' in p for p in rel.parts):
        raise ValueError('unsafe archive member')
    absolute_root = Path(os.path.abspath(root))
    allowed = [Path(os.path.abspath(p)).resolve() for p in allowed_roots]
    resolved_root = absolute_root.resolve()
    if not any(resolved_root != p and resolved_root.is_relative_to(p) for p in allowed):
        raise ValueError('source root outside explicit allowed roots')
    if resolved_root != absolute_root:
        raise ValueError('aliased source root')
    path = absolute_root.joinpath(*rel.parts)
    parent = path.parent
    while parent != absolute_root:
        if parent.is_symlink() or (hasattr(parent, 'is_junction') and parent.is_junction()):
            raise ValueError('aliased member parent')
        parent = parent.parent
    if not path.parent.resolve().is_relative_to(resolved_root):
        raise ValueError('resolved member escapes source root')
    return path


def retire_members(*, roots: Mapping[str, str], members: Mapping[str, dict],
                   allowed_roots: Iterable[Path], journal: Path,
                   is_tracked: Callable[[Path], bool],
                   protected_roots: Iterable[Path] = (),
                   preserved_sources: frozenset[str] = frozenset(),
                   keep: Callable[[Path], bool] = lambda _: False) -> dict:
    """Hash each current regular member, then unlink only that unchanged member.

    ``preserved_sources`` contains reviewed SHA256 values already published in Git.
    No recursive delete, symlink following or inferred deletion of new files occurs.
    A durable intent precedes each unlink; a durable receipt follows it. A changed
    source, protected file or IO failure is an explicit retained exception.
    """
    allowed_roots = tuple(allowed_roots)
    protected = tuple(Path(os.path.abspath(p)).resolve() for p in protected_roots)
    result = dict(deleted_files=0, deleted_bytes=0, missing=0, retained={})
    parents: set[Path] = set()
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open('a', encoding='utf-8', newline='\n') as stream:
        def record(value: dict) -> None:
            stream.write(json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n')
            stream.flush()
            os.fsync(stream.fileno())

        def retain(reason: str, name: str) -> None:
            counts = result['retained']
            counts[reason] = counts.get(reason, 0) + 1
            record(dict(action='retained', member=name, reason=reason))

        for name, expected in members.items():
            try:
                label, relative = name.split('/', 1)
                p = member_path(Path(roots[label]), relative, allowed_roots)
                if '.git' in p.parts or any(p.is_relative_to(r) for r in protected):
                    retain('protected_root_or_git_metadata', name)
                    continue
                if not p.exists() and not p.is_symlink():
                    result['missing'] += 1
                    continue
                before = p.lstat()
                if not stat.S_ISREG(before.st_mode):
                    retain('nonregular_or_link', name)
                    continue
                if keep(p) or is_tracked(p):
                    retain('working_file', name)
                    continue
                source = p.suffix.lower() in SOURCE_SUFFIXES or p.name == 'CMakeLists.txt'
                if source and expected['sha256'] not in preserved_sources:
                    retain('source_not_published_by_retirement', name)
                    continue
                if before.st_size != expected['bytes'] or sha256_file(p) != expected['sha256']:
                    retain('changed_since_archive', name)
                    continue
                after = p.lstat()
                signature = lambda s: (s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                if signature(before) != signature(after):
                    retain('changed_during_verification', name)
                    continue
                record(dict(action='unlink_intent', member=name, source=str(p),
                            sha256=expected['sha256'], bytes=before.st_size))
                p.unlink()
                record(dict(action='unlinked', member=name, source=str(p),
                            bytes=before.st_size, last_link=before.st_nlink == 1))
                result['deleted_files'] += 1
                result['deleted_bytes'] += before.st_size
                root = Path(os.path.abspath(roots[label]))
                parent = p.parent
                while parent.is_relative_to(root):
                    parents.add(parent)
                    if parent == root:
                        break
                    parent = parent.parent
            except (OSError, ValueError, KeyError) as exc:
                retain(type(exc).__name__ + ':' + str(exc)[:160], name)
    # rmdir succeeds only for truly empty directories, including after a race.
    for p in sorted(parents, key=lambda p: len(p.parts), reverse=True):
        try:
            p.rmdir()
        except OSError:
            pass
    return result
