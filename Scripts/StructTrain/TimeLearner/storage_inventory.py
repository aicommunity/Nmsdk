"""Read-only source discovery for consolidation; a snapshot is never a delete plan.

Every namespace entry is recorded without following links. Content hashes are
added only by a separate verification phase. A changing or unreadable source
prevents claiming complete coverage. SQLite is private maintenance output.
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from .generated_metadata import write_json_record
from .external_archive import _native_path


def _write(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()
    temporary = path.with_suffix(path.suffix+'.pending')
    with temporary.open('wb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    temporary.replace(path)


def _summary(con):
    # Noncovering suffix/inode indexes otherwise trigger millions of random
    # table lookups on a cold HDD. A sequential pass and bounded SQLite sort
    # preserve the same grouping and count each hardlinked inode only once.
    allocated = con.execute(
        'SELECT sum(allocated) FROM (SELECT max(allocated) allocated '
        'FROM entries NOT INDEXED GROUP BY dev,ino)').fetchone()[0]
    if allocated is None and not con.execute('SELECT 1 FROM entries LIMIT 1').fetchone():
        allocated = 0
    return dict(logical_file_bytes=con.execute(
        "SELECT coalesce(sum(size),0) FROM entries NOT INDEXED WHERE kind='file'").fetchone()[0],
        unique_inode_allocated_bytes=allocated,
        file_types=[dict(suffix=s, files=n, logical_bytes=b, allocated_bytes=a)
            for s,n,b,a in con.execute("SELECT suffix,count(*),sum(size),sum(allocated) "
            "FROM entries NOT INDEXED WHERE kind='file' GROUP BY suffix ORDER BY sum(size) DESC")])


def summarize_completed_discovery(output):
    """Read an explicitly closed completed discovery; never change its database.

    Namespace discovery and the derived summary are separate. A caller must
    establish closure before this recovery, retain the original failed/stopped
    attempt and write a distinct acceptance record. No source files are read.
    """
    output = Path(output).resolve(strict=True)
    progress = json.loads((output/'progress.json').read_bytes())
    if not progress.get('complete') or progress.get('errors') != 0:
        raise ValueError('completed_error_free_discovery_required')
    database = output/'inventory.sqlite3'
    con = sqlite3.connect(database.as_uri()+'?mode=ro', uri=True)
    try:
        if con.execute('SELECT count(*) FROM entries').fetchone()[0] != progress['entries']:
            raise ValueError('discovery_entry_count_mismatch')
        result = {**progress, **_summary(con)}
        result.update(coverage_complete=not con.execute('SELECT 1 FROM errors LIMIT 1').fetchone(),
                      content_integrity_verified=False)
        return result
    finally:
        con.close()


def inventory(roots, output, *, excluded=(), minimum_free_bytes=0,
              maximum_database_bytes=2*1024**3):
    output = Path(output).absolute()
    if output.exists() or output.parent.resolve(strict=True) != output.parent:
        raise ValueError('fresh_canonical_inventory_output_required')
    sources = [Path(p).absolute() for p in roots]
    if not sources or len(set(sources)) != len(sources):
        raise ValueError('unique_inventory_roots_required')
    exclusions = [Path(p).absolute() for p in excluded]
    if any(output == p or p.is_relative_to(output) for p in sources):
        raise ValueError('inventory_output_source_overlap')
    for path in sources:
        if path.resolve(strict=True) != path or path.is_symlink() or not path.is_dir():
            raise ValueError('canonical_inventory_source_required:'+str(path))
    output.mkdir()
    exclusions.append(output)
    database = output/'inventory.sqlite3'
    con = sqlite3.connect(database)
    con.executescript('''
      PRAGMA journal_mode=WAL;
      PRAGMA synchronous=NORMAL;
      CREATE TABLE roots(id INTEGER PRIMARY KEY,path TEXT UNIQUE,dev TEXT,ino TEXT);
      CREATE TABLE entries(root_id INTEGER,path TEXT,kind TEXT,size INTEGER,
        allocated INTEGER,dev TEXT,ino TEXT,nlink INTEGER,mtime_ns INTEGER,
        ctime_ns INTEGER,mode INTEGER,suffix TEXT,link_text TEXT,
        PRIMARY KEY(root_id,path));
      CREATE TABLE exclusions(root_id INTEGER,path TEXT,reason TEXT);
      CREATE TABLE errors(root_id INTEGER,path TEXT,operation TEXT,error TEXT);
      CREATE TABLE summary(key TEXT PRIMARY KEY,value TEXT);
    ''')
    started = time.time(); last = started; count = 0; errors = 0
    def progress(complete=False):
        con.commit()
        size = sum(p.stat().st_size for p in output.glob('inventory.sqlite3*'))
        usage = __import__('shutil').disk_usage(output)
        if size > maximum_database_bytes or usage.free < minimum_free_bytes:
            raise ValueError('inventory_disk_budget_exceeded')
        value = dict(kind='timelearner_storage_inventory_progress', schema_version=1,
            started_unix=started, updated_unix=time.time(), entries=count,
            errors=errors, complete=complete, discovery_only=True,
            output_bytes=size, database=str(database))
        _write(output/'progress.json', value)
        return value
    try:
        for root_id, root in enumerate(sources):
            initial = root.stat()
            con.execute('INSERT INTO roots VALUES(?,?,?,?)',
                        (root_id, str(root), str(initial.st_dev), str(initial.st_ino)))
            stack = [root]
            while stack:
                parent = stack.pop()
                try:
                    with os.scandir(_native_path(parent, long_descendants=True)) as entries:
                        for item in entries:
                            # Keep logical paths in the inventory; use the existing
                            # extended-path adapter only at the Windows I/O boundary.
                            path = parent/item.name
                            if any(path == p or path.is_relative_to(p) for p in exclusions):
                                con.execute('INSERT INTO exclusions VALUES(?,?,?)',
                                    (root_id, path.relative_to(root).as_posix(), 'explicit_exclusion'))
                                continue
                            try:
                                # Windows DirEntry.stat may cache st_dev/st_ino=0.
                                # Use the actual file identity for volume boundaries
                                # and physical allocation accounting (also on NTFS).
                                s = _native_path(path, long_descendants=True).lstat() if os.name == 'nt' else item.stat(follow_symlinks=False)
                                relative = path.relative_to(root).as_posix()
                                reparse = bool(getattr(s, 'st_file_attributes', 0) & 1024)
                                kind = ('link' if stat.S_ISLNK(s.st_mode) else
                                        'reparse' if reparse else 'directory' if stat.S_ISDIR(s.st_mode)
                                        else 'file' if stat.S_ISREG(s.st_mode) else 'special')
                                link = os.readlink(_native_path(path, long_descendants=True)) if kind == 'link' else None
                                allocated = getattr(s, 'st_blocks', 0)*512 if os.name == 'posix' else None
                                con.execute('INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                    (root_id, relative, kind, s.st_size, allocated, str(s.st_dev),
                                     str(s.st_ino), s.st_nlink, s.st_mtime_ns, s.st_ctime_ns,
                                     s.st_mode, path.suffix.lower(), link))
                                if kind == 'directory':
                                    if s.st_dev == initial.st_dev:
                                        stack.append(path)
                                    else:
                                        con.execute('INSERT INTO exclusions VALUES(?,?,?)',
                                            (root_id, relative, 'separate_filesystem'))
                                count += 1
                            except (OSError, ValueError) as error:
                                errors += 1
                                con.execute('INSERT INTO errors VALUES(?,?,?,?)',
                                            (root_id, str(path), 'entry', repr(error)))
                            if count % 10000 == 0 or time.time()-last > 10:
                                progress(); last = time.time()
                except OSError as error:
                    errors += 1
                    con.execute('INSERT INTO errors VALUES(?,?,?,?)',
                                (root_id, str(parent), 'directory', repr(error)))
            current = root.stat()
            if (initial.st_dev, initial.st_ino) != (current.st_dev, current.st_ino):
                raise ValueError('inventory_root_identity_changed')
        con.execute('CREATE INDEX entries_size ON entries(kind,size)')
        con.execute('CREATE INDEX entries_inode ON entries(dev,ino)')
        con.execute('CREATE INDEX entries_suffix ON entries(suffix)')
        result = progress(True)
        result['coverage_complete'] = errors == 0
        result['content_integrity_verified'] = False
        result.update(_summary(con))
        con.execute('INSERT INTO summary VALUES(?,?)', ('result', json.dumps(result)))
        con.commit(); con.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        write_json_record(output/'result.json', result, output_root=output)
        return result
    except BaseException as error:
        con.commit()
        write_json_record(output/'failure.json', dict(kind='timelearner_storage_inventory_failure',
            error=repr(error), entries=count, coverage_complete=False,
            data_files_changed=False), output_root=output)
        raise
    finally:
        con.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', action='append', required=True)
    parser.add_argument('--exclude', action='append', default=[])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--minimum-free-bytes', type=int, default=0)
    parser.add_argument('--maximum-database-bytes', type=int, default=2*1024**3)
    args = parser.parse_args(argv)
    result = inventory(args.root, args.output, excluded=args.exclude,
        minimum_free_bytes=args.minimum_free_bytes,
        maximum_database_bytes=args.maximum_database_bytes)
    print(json.dumps({k:v for k,v in result.items() if k != 'file_types'}), flush=True)
    return 0 if result['coverage_complete'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
