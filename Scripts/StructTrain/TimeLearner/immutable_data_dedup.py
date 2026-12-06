"""Share exact bytes of explicitly closed, immutable historical data on POSIX.

Both names survive. Sharing is restricted to regular singly linked files on
one volume, with equal complete SHA256 and fresh preimages. Both become read
only before replacement: future writable experiments must materialize copies.
The caller supplies closed-job evidence and owns a whole-root write lease;
this module cannot establish that an arbitrary external writer has stopped.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import uuid


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _root(value):
    p = Path(value).absolute()
    _require(p.is_dir() and p.resolve(strict=True) == p and
             not any(q.is_symlink() for q in (p, *p.parents)), 'dedup_root_alias')
    s = p.stat()
    return p, [str(s.st_dev), str(s.st_ino)]


def _path(root, name):
    p = PurePosixPath(name)
    _require(type(name) is str and p.parts and not p.is_absolute() and
             str(p) == name and '\\' not in name and
             not any(v in ('.', '..') for v in p.parts) and
             not any(v in name.lower() for v in ('axone', 'arbor')), 'dedup_path_scope')
    path = root.joinpath(*p.parts)
    _require(path.resolve(strict=True) == path and
             not any(q.is_symlink() for q in (path, *path.parents)), 'dedup_file_alias')
    return path


def _identity(s):
    return [str(s.st_dev), str(s.st_ino), s.st_size, s.st_mtime_ns,
            s.st_ctime_ns, s.st_nlink, s.st_mode, s.st_uid]


def _record(root, name):
    path = _path(root, name)
    with path.open('rb') as stream:
        before = os.fstat(stream.fileno())
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and
                 before.st_uid == os.getuid(), 'dedup_requires_owned_independent_regular_file')
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024**2), b''):
            digest.update(block)
        after = os.fstat(stream.fileno())
    _require(_identity(before) == _identity(after) == _identity(path.lstat()),
             'dedup_source_changed')
    return dict(path=name, sha256=digest.hexdigest(), identity=_identity(after),
                allocated_bytes=after.st_blocks*512)


def make_plan(root, pairs, *, closure_evidence):
    _require(os.name == 'posix', 'dedup_posix_required')
    root, identity = _root(root)
    _require(type(closure_evidence) is dict and closure_evidence and
             type(pairs) is list and 0 < len(pairs) <= 1000, 'dedup_closed_scope_required')
    names = [name for pair in pairs for name in pair]
    _require(all(type(p) is list and len(p) == 2 for p in pairs) and
             len(names) == len(set(names)), 'dedup_disjoint_explicit_pairs_required')
    rows = []
    for keeper, target in pairs:
        k, t = _record(root, keeper), _record(root, target)
        _require(k['identity'][0] == t['identity'][0] and
                 k['identity'][2] == t['identity'][2] and k['sha256'] == t['sha256'],
                 'dedup_bytes_differ')
        rows.append(dict(keeper=k, target=t))
    return dict(kind='timelearner_immutable_data_dedup_plan', schema_version=1,
                root=str(root), root_identity=identity, closure_evidence=closure_evidence,
                rows=rows, allocated_bytes_reclaimable=sum(r['target']['allocated_bytes'] for r in rows),
                scientific_verdict=None)


def _lease(registry, token, root):
    registry.validate_paths(token)
    found = [r for r in registry.inspect()['leases'] if r['token'] == token]
    _require(len(found) == 1 and found[0]['state'] == 'held' and
             any(r['canonical_path'] == str(root) and r['access'] == 'write'
                 for r in found[0]['resources']), 'dedup_whole_root_write_lease_required')


def apply_plan(plan, registry, token, journal):
    _require(os.name == 'posix' and plan['kind'] == 'timelearner_immutable_data_dedup_plan'
             and plan['schema_version'] == 1 and plan['closure_evidence'], 'dedup_plan_schema')
    root, identity = _root(plan['root'])
    _require(identity == plan['root_identity'], 'dedup_root_changed')
    _lease(registry, token, root)
    rows = plan['rows']; names = [r[role]['path'] for r in rows for role in ('keeper', 'target')]
    _require(len(names) == len(set(names)) and
             sum(r['target']['allocated_bytes'] for r in rows) == plan['allocated_bytes_reclaimable'],
             'dedup_plan_membership')
    for row in rows:
        for value in row.values():
            _require(_record(root, value['path']) == value, 'dedup_preimage_changed')
        _require(row['keeper']['sha256'] == row['target']['sha256'] and
                 row['keeper']['identity'][2] == row['target']['identity'][2] and
                 row['keeper']['identity'][0] == row['target']['identity'][0], 'dedup_mapping_invalid')
    journal = Path(journal).absolute()
    _require(journal.parent.resolve(strict=True) == journal.parent and
             not journal.is_symlink() and journal.is_relative_to(root) and
             journal.as_posix() not in {str(root/name) for name in names}, 'dedup_journal_scope')
    reclaimed = 0
    with journal.open('x', encoding='utf8') as stream:
        def emit(value):
            stream.write(json.dumps(value, sort_keys=True, allow_nan=False)+'\n')
            stream.flush(); os.fsync(stream.fileno())
        emit(dict(event='validated_plan', plan=plan))
        for row in rows:
            _lease(registry, token, root)
            _require(_root(root)[1] == identity, 'dedup_root_changed')
            for value in row.values():
                _require(_record(root, value['path']) == value, 'dedup_preimage_changed')
            k, t = (_path(root, row[role]['path']) for role in ('keeper', 'target'))
            emit(dict(event='share_intent', **row))
            # Do not silently couple writable working copies. Any later edit
            # needs an independent materialized file, not chmod of a shared inode.
            os.chmod(k, stat.S_IMODE(k.stat().st_mode) & ~0o222)
            os.chmod(t, stat.S_IMODE(t.stat().st_mode) & ~0o222)
            temporary = t.with_name(t.name+'.dedup-'+str(uuid.uuid4()))
            try:
                os.link(k, temporary, follow_symlinks=False)
                _require(t.lstat().st_ino == int(row['target']['identity'][1]) and
                         k.lstat().st_ino == int(row['keeper']['identity'][1]), 'dedup_preimage_replaced')
                os.replace(temporary, t)
            finally:
                if temporary.exists():
                    temporary.unlink()
            directory = os.open(t.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
            ks, ts = k.lstat(), t.lstat()
            _require((ks.st_dev, ks.st_ino) == (ts.st_dev, ts.st_ino) and
                     not ks.st_mode & 0o222 and ks.st_nlink == 2 and
                     ts.st_size == row['target']['identity'][2], 'dedup_postcondition')
            with t.open('rb') as verify:
                checksum = hashlib.sha256()
                for block in iter(lambda: verify.read(1024**2), b''):
                    checksum.update(block)
                digest = checksum.hexdigest()
            _require(digest == row['target']['sha256'], 'dedup_shared_bytes_changed')
            reclaimed += row['target']['allocated_bytes']
            emit(dict(event='shared_readonly', keeper=row['keeper']['path'],
                      target=row['target']['path'], sha256=digest, allocated_bytes_reclaimed=row['target']['allocated_bytes']))
        result = dict(kind='timelearner_immutable_data_dedup_result', schema_version=1,
                      files_shared=len(rows), allocated_bytes_reclaimed=reclaimed,
                      all_original_names_preserved=True, all_bytes_verified=True,
                      shared_files_readonly=True, scientific_verdict=None)
        emit(dict(event='complete', result=result))
    return result


def share_closed_group(root, names, registry, token, journal, *, closure_evidence):
    """Share an explicitly frozen group, hashing every independent inode once.

    This is for closed historical trees, never writable runtimes. Before the
    complete hashes, every member is made read-only. Fresh inode/size/time/mode
    preimages must remain identical through replacement. Linking changes only
    the keeper's ctime/link count; its verified bytes are never rewritten.
    No automatic continuation of a partial journal is provided.
    """
    _require(os.name == 'posix', 'dedup_posix_required')
    root, root_identity = _root(root)
    _require(type(closure_evidence) is dict and closure_evidence and
             type(names) is list and 2 <= len(names) <= 64 and
             len(set(names)) == len(names), 'dedup_closed_group_required')
    _lease(registry, token, root)
    paths = [_path(root, n) for n in names]
    before = [p.lstat() for p in paths]
    _require(all(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and
                 s.st_uid == os.getuid() and s.st_dev == before[0].st_dev and
                 s.st_size == before[0].st_size for s in before) and
             len({s.st_ino for s in before}) == len(before),
             'dedup_requires_owned_independent_equal_size_files')
    journal = Path(journal).absolute()
    _require(journal.parent.resolve(strict=True) == journal.parent and
             journal.is_relative_to(root) and journal not in paths,
             'dedup_journal_scope')
    with journal.open('x', encoding='utf8') as stream:
        def emit(value):
            stream.write(json.dumps(value, sort_keys=True, allow_nan=False)+'\n')
            stream.flush(); os.fsync(stream.fileno())
        emit(dict(event='freeze_group_intent', root=str(root),
                  root_identity=root_identity, names=names,
                  preimages=[_identity(s) for s in before],
                  closure_evidence=closure_evidence))
        for path, old in zip(paths, before):
            _require(_identity(path.lstat()) == _identity(old), 'dedup_preimage_changed')
            os.chmod(path, stat.S_IMODE(old.st_mode) & ~0o222)
        rows = []
        for name in names:
            row = _record(root, name)
            _require(not row['identity'][6] & 0o222, 'dedup_group_not_readonly')
            rows.append(row); emit(dict(event='frozen_member_hashed', record=row))
        _require(len({r['sha256'] for r in rows}) == 1, 'dedup_bytes_differ')
        for row, path in zip(rows, paths):
            _require(_identity(path.lstat()) == row['identity'], 'dedup_preimage_changed')
        keeper, expected = paths[0], rows[0]['identity']
        reclaimed = 0
        for path, row in zip(paths[1:], rows[1:]):
            _lease(registry, token, root)
            _require(_root(root)[1] == root_identity and
                     _identity(keeper.lstat()) == expected and
                     _identity(path.lstat()) == row['identity'], 'dedup_preimage_changed')
            emit(dict(event='share_intent', keeper=names[0], target=row['path'],
                      sha256=row['sha256'], keeper_identity=expected,
                      target_identity=row['identity']))
            temporary = path.with_name(path.name+'.dedup-'+str(uuid.uuid4()))
            try:
                os.link(keeper, temporary, follow_symlinks=False)
                # The link changes only ctime and nlink of the retained inode.
                k = keeper.lstat()
                _require(_identity(path.lstat()) == row['identity'] and
                         [str(k.st_dev), str(k.st_ino), k.st_size, k.st_mtime_ns,
                          k.st_nlink, k.st_mode, k.st_uid] ==
                         [expected[0], expected[1], expected[2], expected[3],
                          expected[5]+1, expected[6], expected[7]],
                         'dedup_preimage_changed')
                os.replace(temporary, path)
            finally:
                if temporary.exists():temporary.unlink()
            descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:os.fsync(descriptor)
            finally:os.close(descriptor)
            expected = _identity(keeper.lstat())
            _require(_identity(path.lstat()) == expected and
                     not expected[6] & 0o222, 'dedup_group_postcondition')
            reclaimed += row['allocated_bytes']
            emit(dict(event='shared_readonly', keeper=names[0], target=row['path'],
                      sha256=row['sha256'], allocated_bytes_reclaimed=row['allocated_bytes']))
        _require(all(_identity(p.lstat()) == expected for p in paths),
                 'dedup_group_final_identity_changed')
        result = dict(kind='timelearner_immutable_data_group_dedup_result', schema_version=1,
                      files=len(paths), redundant_copies_removed=len(paths)-1,
                      allocated_bytes_reclaimed=reclaimed,
                      all_original_names_preserved=True, all_bytes_verified=True,
                      shared_files_readonly=True, sha256=rows[0]['sha256'],
                      scientific_verdict=None)
        emit(dict(event='complete', result=result))
        return result
