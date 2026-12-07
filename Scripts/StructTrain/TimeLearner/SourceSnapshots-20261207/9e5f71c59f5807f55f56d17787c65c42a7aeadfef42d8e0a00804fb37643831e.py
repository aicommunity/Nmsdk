"""Verify only three declared restored caches against exact immutable NAS archives.

No deletion, extraction, model import/calculation, or NAS writes. One sequential
tar pass verifies regular member bytes and hardlink identities. Local candidates
are hashed separately; a resulting manifest is still subject to Root's pending-
reference decision before any unlink.
"""
from pathlib import Path, PurePosixPath
import datetime
import hashlib
import json
import os
import posixpath
import resource
import sqlite3
import subprocess
import sys
import tarfile

sys.dont_write_bytecode = True
MAX_OUTPUT = 2 * 1024**2


def file_hash(path):
    before = path.stat()
    h = hashlib.sha256()
    n = 0
    with path.open('rb') as f:
        while b := f.read(1024**2):
            n += len(b)
            h.update(b)
    after = path.stat()
    assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns) == (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
    assert n == before.st_size
    return dict(bytes=n,sha256=h.hexdigest())


def relative(name):
    p = PurePosixPath(name)
    assert name and not p.is_absolute() and '..' not in p.parts
    return p


def verify_tar(path, expected):
    seen = {}
    links = {}
    expanded = 0
    with tarfile.open(path, 'r|*') as archive:
        for m in archive:
            name = m.name.removeprefix('./')
            relative(name)
            if m.isdir():
                continue
            assert name in expected and name not in seen and name not in links
            if m.isreg():
                h = hashlib.sha256()
                n = 0
                stream = archive.extractfile(m)
                while b := stream.read(1024**2):
                    n += len(b)
                    h.update(b)
                assert n == m.size
                seen[name] = dict(bytes=n,sha256=h.hexdigest())
                expanded += n
                assert expanded <= 8*1024**3
            elif m.islnk():
                links[name] = m.linkname.removeprefix('./')
            elif m.issym():
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name),m.linkname))
                relative(target)
                links[name] = target
            else:
                raise ValueError('Unsupported nonregular archive member')
    for _ in range(len(links)+1):
        done = []
        for name,target in links.items():
            if target in seen:
                seen[name] = seen[target]
                done.append(name)
        for name in done:
            del links[name]
        if not links:
            break
        assert done, 'Unresolved archive alias graph'
    assert set(seen) == set(expected)
    for name,row in seen.items():
        assert row == expected[name], ('NAS member differs from declared manifest',name)
    return dict(members=len(seen),unique_regular_payload_bytes=expanded,all_member_SHA_size_verified=True)


def run_case(case, nas):
    root = Path(case['cache_root'])
    assert root.is_dir() and not root.is_symlink() and root.resolve() == root
    primary = case['NAS_primary']
    source = nas / relative(primary['object'])
    assert not source.is_symlink()
    assert file_hash(source) == dict(bytes=primary['bytes'],sha256=primary['sha256'])
    if 'NAS_manifest' in case:
        ref = case['NAS_manifest']
        p = nas / relative(ref['object'])
        assert file_hash(p) == dict(bytes=ref['bytes'],sha256=ref['sha256'])
        manifest = json.loads(p.read_bytes())
        full = manifest['members']
        prefix = case['member_prefix']
        expected = case['expected_members']
        assert {k.removeprefix(prefix):v for k,v in full.items() if k.startswith(prefix)} == expected
    else:
        manifest = case['manifest']
        full = manifest['members']
        expected = case['expected_members']
    assert manifest['archive_sha256'] == primary['sha256'] and manifest['archive_bytes'] == primary['bytes']
    archive_check = verify_tar(source,full)
    actual = {}
    for parent,dirs,files in os.walk(root,followlinks=False):
        assert all(not (Path(parent)/d).is_symlink() for d in dirs)
        for name in files:
            p = Path(parent)/name
            assert not p.is_symlink() and p.is_file()
            actual[p.relative_to(root).as_posix()] = p
    missing=set(expected)-set(actual)
    assert not(set(actual)-set(expected)), 'Unexpected extra cache paths; no deletion clearance'
    assert missing==set(case.get('allowed_legacy_missing_aliases',[])), 'Unexpected missing cache paths' 
    rows = []
    inodes = {}
    for name,p in sorted(actual.items()):
        observed = file_hash(p)
        assert observed == expected[name], ('Cache differs from exact NAS manifest',str(p))
        s = p.stat()
        row = dict(path=str(p),relative=name,bytes=s.st_size,sha256=observed['sha256'],
            allocated_bytes=s.st_blocks*512,device=s.st_dev,inode=s.st_ino,nlink=s.st_nlink,mtime_ns=s.st_mtime_ns)
        rows.append(row)
        inodes.setdefault((s.st_dev,s.st_ino),[]).append(row)
    recoverable = sum(v[0]['allocated_bytes'] for v in inodes.values() if v[0]['nlink'] == len(v))
    return dict(name=case['name'],cache_root=str(root),NAS_primary=primary,NAS_stream_verification=archive_check,
        local_files=len(rows),local_logical_bytes=sum(r['bytes'] for r in rows),
        no_extra_local_files=True,all_local_SHA_size_equal_NAS_manifest=True,
        original_cache_complete=not missing,declared_legacy_missing_aliases={name:expected[name] for name in sorted(missing)},
        missing_aliases_not_recreated=True,
        recoverable_allocated_bytes_if_all_listed_links_removed=recoverable,files=rows,
        deletion_performed=False,pending_reference_clearance='Root review required; this helper does not infer future need')


def main():
    q = json.loads((Path(__file__).parent/'request.json').read_bytes())
    out = Path(q['output'])
    assert out.parent == Path('/home/user/timelearner-refactor/readbacks') and not out.exists()
    nas = Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    marker = (nas/'archive.root.json').read_bytes()
    assert len(marker)==339 and hashlib.sha256(marker).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
    memory = int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    disk = os.statvfs(out.parent)
    assert memory>=4*1024**3 and disk.f_bavail*disk.f_frsize>=1024**3+q['disk_bytes']
    db = Path('/home/user/timelearner-refactor/resource-reservations.sqlite3')
    connection = sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=10)
    try:
        connection.execute('BEGIN')
        capacity=json.loads(dict(connection.execute('SELECT key,value FROM metadata'))['capacity'])
        held=[json.loads(r[0]) for r in connection.execute("SELECT demands FROM leases WHERE state='held'")]
        available={k:capacity[k]-sum(r[k] for r in held) for k in capacity}
        assert available['memory_bytes']>=q['memory_bytes'] and available['disk_bytes']>=q['disk_bytes']
    finally:
        connection.close()
    actor=Path(q['actor'])
    env=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
    assert subprocess.check_output(['git','-C',str(actor),'rev-parse','HEAD'],env=env).decode().strip()==q['actor_commit']
    sys.path.insert(0,str(actor))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    registry=Reservations.open_existing(Path(q['registry']))
    resources=[dict(path=str(actor),access='read'),dict(path=str(nas),access='read'),dict(path=str(out),access='write')]
    resources.extend(dict(path=c['cache_root'],access='read') for c in q['cases'])
    lease=registry.reserve(out.name,resources,ttl_seconds=q['maximum_wall_seconds'],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['disk_bytes']))
    try:
        out.mkdir()
        owner=dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),cgroup=Path('/proc/self/cgroup').read_text())
        for name,value in [('owner',owner),('reservation',lease),('headroom',dict(primary_available=available,OS_memory=memory,root_free=disk.f_bavail*disk.f_frsize))]:
            (out/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
        resource.setrlimit(resource.RLIMIT_AS,(q['memory_bytes'],q['memory_bytes']))
        resource.setrlimit(resource.RLIMIT_CPU,(600,600))
        results=[]
        for case in q['cases']:
            one=run_case(case,nas)
            raw_case=(json.dumps(one,indent=2)+'\n').encode()
            assert len(raw_case)<=MAX_OUTPUT
            with (out/(case['name']+'-proof.json')).open('xb')as f:f.write(raw_case)
            results.append(one)
        result=dict(kind='Nmsdk_exact_restored_cache_duplicate_proof',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            no_deletion=True,native_execution=False,full_scientific_audit=False,scientific_verdict=None,cases=results,
            total_recoverable_allocated_bytes=sum(r['recoverable_allocated_bytes_if_all_listed_links_removed'] for r in results),
            Root_reference_approval_still_required=True)
        raw=(json.dumps(result,indent=2,allow_nan=False)+'\n').encode()
        assert len(raw)<=MAX_OUTPUT
        with (out/'verified-cache-files.json').open('xb') as f:
            f.write(raw)
        print(json.dumps(dict(verification_complete=True,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),recoverable=result['total_recoverable_allocated_bytes'],no_deletion=True)))
    except Exception as error:
        (out/'failure.json').write_text(json.dumps(dict(error=type(error).__name__,reason=str(error)[:2000],no_deletion=True),indent=2)+'\n')
        raise
    finally:
        registry.release(lease['token'],note='Closed bounded three-cache byte verification; no deletion or native execution')


if __name__=='__main__':
    main()
