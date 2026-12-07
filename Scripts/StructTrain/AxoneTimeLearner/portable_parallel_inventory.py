"""Bounded parallel hashing of an immutable tree, including long Windows paths."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import hashlib
import os
from pathlib import Path
import stat
import time


def need(condition, reason):
    if not condition:raise ValueError('portable_parallel_inventory_'+reason)


def io_path(path):
    path=Path(path).absolute()
    if os.name!='nt' or str(path).startswith('\\\\?\\'):return path
    name=str(path)
    return Path('\\\\?\\UNC\\'+name[2:] if name.startswith('\\\\') else '\\\\?\\'+name)


def signature(value):
    return value.st_size,value.st_mtime_ns,value.st_ino


def regular(value):
    return stat.S_ISREG(value.st_mode) and not getattr(value,'st_file_attributes',0)&0x400


def scan(root,*,functional_only=False,maximum_bytes=2*1024**3,maximum_members=150000,progress=None):
    """Enumerate once; DirEntry.stat avoids several extra Windows calls per entry."""
    root=io_path(root)
    need(type(functional_only) is bool and type(maximum_bytes) is int and maximum_bytes>0 and
        type(maximum_members) is int and maximum_members>0,'arguments')
    for path in (root,*root.parents):
        value=path.stat(follow_symlinks=False)
        need(not getattr(value,'st_file_attributes',0)&0x400 and not stat.S_ISLNK(value.st_mode),'root_reparse')
    need(root.is_dir(),'root_directory')
    rows={};seen=set();pending=[root];total=0;started=time.monotonic();last=started
    while pending:
        directory=pending.pop()
        with os.scandir(directory) as entries:
            for entry in entries:
                value=entry.stat(follow_symlinks=False)
                need(not getattr(value,'st_file_attributes',0)&0x400 and not stat.S_ISLNK(value.st_mode),'entry_reparse')
                if functional_only and entry.name=='.git':continue
                path=Path(entry.path)
                if stat.S_ISDIR(value.st_mode):pending.append(path);continue
                need(regular(value),'entry_not_regular')
                name=path.relative_to(root).as_posix()
                need(name.casefold() not in seen,'case_alias');seen.add(name.casefold())
                need(len(rows)<maximum_members and value.st_size<=maximum_bytes-total,'budget')
                # Windows DirEntry.stat may omit inode; compare size/mtime here,
                # then verify the real open handle's identity inside digest().
                rows[name]=(value.st_size,value.st_mtime_ns);total+=value.st_size
                now=time.monotonic()
                if progress and now-last>=5:
                    progress(dict(stage='enumerating',files=len(rows),bytes=total,elapsed_seconds=now-started));last=now
    if progress:progress(dict(stage='enumerated',files=len(rows),bytes=total,elapsed_seconds=time.monotonic()-started))
    return dict(sorted(rows.items()))


def digest(path,expected):
    path=io_path(path);before=path.stat(follow_symlinks=False)
    need(regular(before) and (before.st_size,before.st_mtime_ns)==expected,'changed_before_hash')
    with path.open('rb') as stream:
        opened=os.fstat(stream.fileno());need(signature(opened)==signature(before),'open_identity')
        sha=hashlib.file_digest(stream,'sha256').hexdigest()
        need(signature(os.fstat(stream.fileno()))==signature(opened),'changed_open_file')
    after=path.stat(follow_symlinks=False)
    need(regular(after) and signature(after)==signature(before),'changed_after_hash')
    return dict(bytes=before.st_size,sha256=sha)


def inventory(root,*,workers=8,functional_only=False,maximum_bytes=2*1024**3,maximum_members=150000,progress=None):
    need(type(workers) is int and 1<=workers<=16,'workers')
    root=io_path(root);started=time.monotonic()
    names=scan(root,functional_only=functional_only,maximum_bytes=maximum_bytes,maximum_members=maximum_members,progress=progress)
    records={};items=iter(names.items());pending={};total=0;last=started
    with ThreadPoolExecutor(max_workers=workers,thread_name_prefix='axone-hash') as pool:
        def fill():
            while len(pending)<workers*4:
                try:name,expected=next(items)
                except StopIteration:break
                pending[pool.submit(digest,root/name,expected)]=name
        fill()
        while pending:
            done,_=wait(pending,timeout=5,return_when=FIRST_COMPLETED)
            for future in done:
                name=pending.pop(future);row=future.result();records[name]=row;total+=row['bytes']
            fill();now=time.monotonic()
            if progress and (now-last>=5 or not pending):
                progress(dict(stage='hashing',files=len(records),expected_files=len(names),bytes=total,
                    workers=workers,elapsed_seconds=now-started));last=now
    need(len(records)==len(names),'incomplete_hashes')
    need(scan(root,functional_only=functional_only,maximum_bytes=maximum_bytes,maximum_members=maximum_members)==names,'namespace_changed')
    return dict(sorted(records.items()))
