"""Root-cleared exact 946-file duplicate-cache deletion; no models or builds."""
from pathlib import Path, PurePosixPath
import datetime, hashlib, json, os, resource, sqlite3, stat, subprocess, sys, tarfile, time
sys.dont_write_bytecode = True

ROOTS = (
    '/home/user/timelearner-refactor/requests/restored-full-training-frozen8-report-a1/restored',
    '/home/user/timelearner-refactor/requests/restored-fast-frozen8-report-a1/restored',
)
MANIFEST_SHA = 'b4002c3bdf2cd83d9727f721f5cadadc8212bd10317f580e404bf21088db9dbe'
MARKER_SHA = '86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
MAX_OUTPUT = 8 * 1024**2
CONTROL = Path(__file__).parent
ENV = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0')
NAS_BYTES = 0

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.preloadIndex=false', '-c', 'index.threads=1', '-C', str(CONTROL), *args], env=ENV).decode().strip()

def atomic_new(path, raw):
    assert not path.exists() and not path.is_symlink(), path
    with path.open('xb') as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def json_new(path, value):
    raw = (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()
    assert len(raw) <= MAX_OUTPUT
    atomic_new(path, raw)
    return dict(path=str(path), bytes=len(raw), sha256=sha_bytes(raw))

def nas_json_new(path, value):
    global NAS_BYTES
    n=len((json.dumps(value, indent=2, allow_nan=False)+'\n').encode())
    assert NAS_BYTES+n<=MAX_OUTPUT
    result=json_new(path,value);NAS_BYTES+=n
    return result

def row_stat(s):
    return dict(device=s.st_dev, inode=s.st_ino, nlink=s.st_nlink,
                bytes=s.st_size, mtime_ns=s.st_mtime_ns)

def check_stat(s, row):
    assert stat.S_ISREG(s.st_mode) and row_stat(s) == {k: row[k] for k in row_stat(s)}, row['path']

def secure_dir(path):
    path = PurePosixPath(path)
    assert path.is_absolute() and '..' not in path.parts
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd); fd = child
        return fd
    except BaseException:
        os.close(fd); raise

def file_record(path):
    path = Path(path)
    dfd = secure_dir(path.parent)
    try:
        s = os.stat(path.name, dir_fd=dfd, follow_symlinks=False)
        assert stat.S_ISREG(s.st_mode)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=dfd)
        try:
            assert row_stat(os.fstat(fd)) == row_stat(s), ('open_stat_fstat_metadata_mismatch',str(path),row_stat(s),row_stat(os.fstat(fd)))
            before = os.fstat(fd)
            h = hashlib.sha256(); n = 0
            while True:
                b = os.read(fd, 1024**2)
                if not b: break
                h.update(b); n += len(b)
            after = os.fstat(fd)
            assert row_stat(before) == row_stat(after) and before.st_ctime_ns == after.st_ctime_ns
            assert n == after.st_size
            assert row_stat(os.stat(path.name, dir_fd=dfd, follow_symlinks=False)) == row_stat(after)
        finally: os.close(fd)
        return dict(path=str(path), bytes=n, sha256=h.hexdigest())
    finally: os.close(dfd)

def namespace(root):
    root = Path(root)
    fd = secure_dir(root); os.close(fd)
    assert root.resolve(strict=True) == root
    result = {}
    for parent, dirs, names in os.walk(root, followlinks=False):
        for name in dirs:
            assert stat.S_ISDIR((Path(parent)/name).lstat().st_mode), 'Symlink/non-directory ancestor'
        for name in names:
            path = Path(parent)/name
            s = path.lstat(); assert stat.S_ISREG(s.st_mode), path
            result[path.relative_to(root).as_posix()] = path
    return result

def check_namespace(manifest):
    for c in manifest['cases']:
        actual = namespace(c['cache_root'])
        expected = {r['relative'] for r in c['files']}
        assert set(actual) == expected, ('Changed cache namespace', c['cache_root'])

def check_files(manifest):
    check_namespace(manifest)
    total = 0
    for c in manifest['cases']:
        for row in c['files']:
            check_stat(Path(row['path']).lstat(), row)
            actual = file_record(row['path'])
            assert actual['bytes'] == row['bytes'] and actual['sha256'] == row['sha256']
            check_stat(Path(row['path']).lstat(), row)
            total += 1
    assert total == 946

def proc_record(pid):
    p = Path('/proc')/str(pid)
    try:
        raw = (p/'stat').read_text(); bits = raw.rsplit(') ', 1)[1].split()
        return dict(pid=pid, present=True, start_ticks=bits[19], state=bits[0],
                    cmdline=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace'))
    except FileNotFoundError: return dict(pid=pid, present=False)

def reference_guard(reference):
    hits = []
    tokens = [r.encode() for r in ROOTS] + [Path(r).parent.name.encode() for r in ROOTS]
    for row in reference['files_scanned']:
        path = Path(row['path']); b = path.read_bytes()
        assert len(b) == row['bytes'] and sha_bytes(b) == row['sha256'], ('Changed frozen reference source', str(path))
        assert path.resolve(strict=True).as_posix() == row['resolved']
        assert not any(t in b for t in tokens), ('Frozen/queued reference', str(path))
    assert subprocess.check_output(['git','-c','core.preloadIndex=false','-c','index.threads=1','-C','/home/user/timelearner-refactor/controls/Cold-mode-matrix-Rs-quota-fr1392','rev-parse','HEAD'],env=ENV).decode().strip() == reference['original_controlGit']
    exceptions = []
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            if p.stat().st_uid != os.getuid(): continue
            comm = (p/'comm').read_text().strip()
            values = [(p/'cmdline').read_bytes()]
            values.extend(os.readlink(p/n).encode() for n in ('cwd','exe'))
            for f in (p/'fd').iterdir():
                try: values.append(os.readlink(f).encode())
                except FileNotFoundError: pass
            if any(t in b for b in values for t in tokens): hits.append(dict(pid=int(p.name),comm=comm))
        except FileNotFoundError: pass
        except PermissionError:
            if not p.exists(): continue
            comm = (p/'comm').read_text().strip()
            assert comm in ('sshd','(sd-pam)','ssh-agent'), ('Invisible potentially relevant process',p.name,comm)
            exceptions.append(dict(pid=int(p.name),comm=comm))
    assert not hits, hits
    return dict(UTC=utc(),frozen_files_checked=len(reference['files_scanned']),all_six_old_fr1392_jobs_checked=True,
                target_refs=hits,visibility_exceptions=exceptions,baseline=proc_record(1384656),coordinator=proc_record(4001340))

def lease_capacity(path):
    c = sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True,timeout=10)
    try:
        c.execute('BEGIN')
        capacity=json.loads(dict(c.execute('SELECT key,value FROM metadata'))['capacity'])
        held=[json.loads(r[0]) for r in c.execute("SELECT demands FROM leases WHERE state='held'")]
        return {k:capacity[k]-sum(r[k] for r in held) for k in capacity}
    finally: c.close()

def archive_package(out, names, archive, filename, store, resolve):
    global NAS_BYTES
    space=os.statvfs(archive)
    assert space.f_bavail*space.f_frsize >= 16*1024**3+MAX_OUTPUT
    existing_bytes=sum(p.stat().st_size for p in out.iterdir() if p.is_file())
    assert existing_bytes+sum(p.stat().st_size for _,p in names)+len(names)*1024+65536 < MAX_OUTPUT
    package = out/filename
    with tarfile.open(package,'x:gz',compresslevel=6,dereference=False) as tf:
        for name,path in names:
            assert path.is_file() and not path.is_symlink()
            tf.add(path, arcname=name, recursive=False)
    assert package.stat().st_size <= MAX_OUTPUT
    assert sum(p.stat().st_size for p in out.iterdir() if p.is_file()) <= MAX_OUTPUT
    assert NAS_BYTES+package.stat().st_size <= MAX_OUTPUT
    rec = store(package, root=archive)
    saved = resolve(rec, root=archive)
    expected = {name:file_record(path) for name,path in names}
    seen = {}
    with tarfile.open(saved,'r|gz') as tf:
        for m in tf:
            assert m.isreg() and m.name in expected and m.name not in seen
            h=hashlib.sha256(); n=0
            stream=tf.extractfile(m)
            while b:=stream.read(1024**2): h.update(b); n+=len(b)
            assert n==expected[m.name]['bytes'] and h.hexdigest()==expected[m.name]['sha256']
            seen[m.name]=dict(bytes=n,sha256=h.hexdigest())
    assert set(seen)==set(expected)
    NAS_BYTES+=package.stat().st_size
    return dict(object=rec,members=seen,all_member_SHA_readback_verified=True)

def main():
    allowed=os.sched_getaffinity(0)
    assert allowed
    os.sched_setaffinity(0,{min(allowed)})
    q=json.loads((CONTROL/'request.json').read_bytes())
    assert q['root_clearance_manifest_sha256']==MANIFEST_SHA
    assert git('status','--porcelain','--untracked-files=all') == ''
    head=git('rev-parse','HEAD')
    b=(CONTROL/'approved-manifest.json').read_bytes(); assert sha_bytes(b)==MANIFEST_SHA
    manifest=json.loads(b)
    assert tuple(c['cache_root'] for c in manifest['cases']) == ROOTS
    assert manifest['exact_file_count']==946
    for c in manifest['cases']:
        for r in c['files']:
            p=PurePosixPath(r['path']); root=PurePosixPath(c['cache_root'])
            assert p.is_relative_to(root) and p!=root and '..' not in p.parts and str(p.relative_to(root))==r['relative']
            assert r['nlink']==1
    for name, rec in q['inputs'].items():
        a=file_record(CONTROL/name); assert a['bytes']==rec['bytes'] and a['sha256']==rec['sha256']
    out=Path(q['output']); assert out.parent==Path('/home/user/timelearner-refactor/readbacks')
    assert set(p.name for p in out.iterdir())=={'control.bundle','dispatch.json'}
    archive=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    marker=(archive/'archive.root.json').read_bytes(); assert len(marker)==339 and sha_bytes(marker)==MARKER_SHA
    ns=os.statvfs(archive); assert ns.f_bavail*ns.f_frsize >= 16*1024**3
    rootstat=os.statvfs(out); root_free=rootstat.f_bavail*rootstat.f_frsize
    memory=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))*1024
    assert root_free>=1024**3+q['disk_bytes'] and memory>=4*1024**3
    primary=lease_capacity('/home/user/timelearner-refactor/resource-reservations.sqlite3')
    assert primary['memory_bytes']>=q['memory_bytes'] and primary['disk_bytes']>=q['disk_bytes']
    actor=Path(q['actor']); actor_head=subprocess.check_output(['git','-c','core.preloadIndex=false','-c','index.threads=1','-C',str(actor),'rev-parse','HEAD'],env=ENV).decode().strip()
    actor_status=subprocess.check_output(['git','-c','core.preloadIndex=false','-c','index.threads=1','-C',str(actor),'status','--porcelain','--untracked-files=all'],env=ENV).decode()
    assert actor_head==q['actor_commit'] and not actor_status
    module=actor/'Scripts/StructTrain/TimeLearner/external_archive.py'
    assert file_record(module)['sha256']==q['archive_module_sha256']
    resource_module=actor/'Scripts/StructTrain/TimeLearner/resource_reservations.py'
    assert file_record(resource_module)['sha256']==q['resource_module_sha256']
    sys.path.insert(0,str(actor))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.external_archive import store, resolve
    registry=Reservations.open_existing(Path(q['registry']))
    reference=json.loads((CONTROL/'reference-proof.json').read_bytes())
    resources=[dict(path=str(CONTROL),access='read'),dict(path=str(out),access='write'),dict(path=str(archive),access='read'),dict(path=str(actor),access='read')]
    reference_dirs=sorted({str(Path(r['path']).parent) for r in reference['files_scanned'] if not Path(r['path']).is_relative_to(actor)})
    resources.extend(dict(path=p,access='read') for p in reference_dirs)
    resources.extend(dict(path=r,access='write') for r in ROOTS)
    lease=registry.reserve(out.name,resources,ttl_seconds=q['maximum_wall_seconds'],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['disk_bytes']))
    publication_registry=None
    publication_lease=None
    deleted=[]; durable=False
    try:
        publication_registry=Reservations.open_existing(Path(q['publication_registry']))
        # Schema1 is the existing publication directory-lock contract. Local
        # quantity admission remains in the schema2 artifact-IO lease above;
        # NAS bytes are separately bounded and guarded by actual NAS headroom.
        publication_lease=publication_registry.reserve(out.name+'-NAS-publication',[dict(path=str(archive),access='write')],ttl_seconds=q['maximum_wall_seconds'])
        resource.setrlimit(resource.RLIMIT_AS,(q['memory_bytes'],q['memory_bytes']))
        resource.setrlimit(resource.RLIMIT_CPU,(600,600))
        unit=os.environ.get('INVOCATION_ID','')
        cg=Path('/proc/self/cgroup').read_text()
        cgpath=Path('/sys/fs/cgroup')/cg.strip().split('::',1)[1].lstrip('/')
        limits={n:(cgpath/n).read_text().strip() for n in ('memory.max','memory.swap.max','pids.max','cpu.max','cgroup.controllers') if (cgpath/n).exists()}
        assert limits['memory.max']=='1073741824' and limits['memory.swap.max']=='0' and limits['pids.max']=='16'
        owner=dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=unit,cgroup=cg,actual_cgroup_limits=limits,actual_cpu_affinity=sorted(os.sched_getaffinity(0)))
        json_new(out/'owner.json',owner);json_new(out/'reservation.json',lease)
        json_new(out/'NAS-publication-directory-lease.json',publication_lease)
        json_new(out/'headroom.json',dict(UTC=utc(),primary_available=primary,OS_memory_available=memory,root_free_before=root_free))
        before=reference_guard(reference)
        check_files(manifest)
        nas_checks=[]
        for c in manifest['cases']:
            r=c['NAS_primary']; p=archive/r['object']
            a=file_record(p);assert a['bytes']==r['bytes'] and a['sha256']==r['sha256']
            nas_checks.append(a)
        json_new(out/'fresh-preflight.json',dict(UTC=utc(),local_files_SHA_identity_verified=946,noextras=True,NAS_objects=nas_checks,reference_guard=before))
        control_names=git('ls-tree','-rz','--name-only','HEAD').split('\0')
        names=[('control/'+n,CONTROL/n) for n in control_names if n]
        names.extend(('dispatch/'+p.name,p) for p in sorted(out.iterdir()) if p.is_file())
        preserved=archive_package(out,names,archive,'pre-mutation-proof.tar.gz',store,resolve)
        pre=dict(kind='Elder_two_restored_cache_approved_cleanup_pre_mutation',schema_version=1,UTC=utc(),manifest_sha256=MANIFEST_SHA,
                 control_commit=head,owner=owner,lease_token=lease['token'],evidence=preserved,deletion_started=False,
                 exact_file_count=946,approved_allocated_bytes=3186925568,global_NAS_quantity=False,
                 NAS_admission='Existing schema1 publication directory lock; <=8MiB cumulative artifacts and actual free floor16GiB; local quantity admission in existing artifactIO schema2',
                 source_operator=dict(path=str(actor),HEAD=actor_head,status=actor_status,archive_module=file_record(module)))
        pre_catalog=archive/'experiments/2026-11-29/Elder-two-restored-cache-cleanup-fr1744-pre-mutation.json'
        pre_record=nas_json_new(pre_catalog,pre)
        nas_readback_attempts=[]
        for attempt in range(3):
            try:
                observed=file_record(pre_catalog)
            except AssertionError as mismatch:
                nas_readback_attempts.append(dict(attempt=attempt+1,metadata_mismatch=str(mismatch)))
                if attempt==2:raise
                time.sleep(0.5)
                continue
            assert observed==pre_record, ('NAS catalog SHA/size mismatch',observed,pre_record)
            nas_readback_attempts.append(dict(attempt=attempt+1,strict_metadata_and_SHA_readback_passed=True))
            break
        json_new(out/'NAS-catalog-strict-readback.json',dict(UTC=utc(),attempts=nas_readback_attempts))
        json_new(out/'durable-NAS-pre-mutation-receipt.json',dict(catalog=pre_record,evidence=preserved))
        durable=True
        # Refresh after evidence publication; no mutation is permitted before both guards pass.
        check_namespace(manifest)
        final_guard=reference_guard(reference)
        json_new(out/'final-before-unlink-reference-guard.json',final_guard)
        journal=out/'unlink-receipt.jsonl'
        with journal.open('xb') as log:
            outfd=os.open(out,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(outfd)
            finally:os.close(outfd)
            def logrow(row):
                log.write((json.dumps(row,sort_keys=True)+'\n').encode());log.flush();os.fsync(log.fileno())
            for c in manifest['cases']:
                root=c['cache_root']
                for row in c['files']:
                    path=Path(row['path']);dfd=secure_dir(path.parent)
                    try:
                        s=os.stat(path.name,dir_fd=dfd,follow_symlinks=False);check_stat(s,row)
                        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=dfd)
                        try:
                            first=os.fstat(fd);check_stat(first,row)
                            h=hashlib.sha256();n=0
                            while b:=os.read(fd,1024**2):n+=len(b);h.update(b)
                            last=os.fstat(fd);check_stat(last,row)
                            assert first.st_ctime_ns==last.st_ctime_ns and n==row['bytes'] and h.hexdigest()==row['sha256']
                            check_stat(os.stat(path.name,dir_fd=dfd,follow_symlinks=False),row)
                            logrow(dict(UTC=utc(),action='intent',**row))
                            # Refresh after the fsynced intent record. No concurrent
                            # writer is admitted; stat+unlink are not one syscall.
                            check_stat(os.stat(path.name,dir_fd=dfd,follow_symlinks=False),row)
                            os.unlink(path.name,dir_fd=dfd);os.fsync(dfd)
                            assert not os.path.lexists(path)
                            deleted.append(row['path'])
                            logrow(dict(UTC=utc(),action='unlinked',path=row['path'],sha256=row['sha256'],bytes=row['bytes']))
                        finally:os.close(fd)
                    finally:os.close(dfd)
        assert len(deleted)==946
        for c in manifest['cases']:assert not namespace(c['cache_root'])
        assert git('rev-parse','HEAD')==head and git('status','--porcelain','--untracked-files=all')==''
        assert file_record(module)['sha256']==q['archive_module_sha256']
        endstat=os.statvfs(out)
        result=dict(kind='Elder_exact_approved_duplicate_cache_cleanup_result',schema_version=1,UTC=utc(),
                    manifest_sha256=MANIFEST_SHA,deletion_completed=True,deleted_file_count=len(deleted),
                    only_listed_files_unlinked=True,empty_dirs_removed=0,root_free_before=root_free,
                    root_free_after=endstat.f_bavail*endstat.f_frsize,expected_allocated_reclaim=3186925568,
                    baseline=proc_record(1384656),coordinator=proc_record(4001340),control_commit=head,owner=owner,
                    lease_token=lease['token'],publication_lease_token=publication_lease['token'],lease_release='Scheduled in finally; verify both actual SQL states externally after process closure',
                    pre_mutation_catalog=pre_record,global_NAS_quantity=False,no_native_execution=True,no_source_runtime_build_archive_deletion=True)
        json_new(out/'result.json',result)
        receipt_names=[('receipt/'+p.name,p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='pre-mutation-proof.tar.gz']
        receipt=archive_package(out,receipt_names,archive,'completed-receipt.tar.gz',store,resolve)
        nas_json_new(archive/'experiments/2026-11-29/Elder-two-restored-cache-cleanup-fr1744-completed.json',dict(result=result,evidence=receipt))
        print(json.dumps(dict(completed=True,deleted=len(deleted),NAS_completed_receipt=receipt['object'],root_free_after=result['root_free_after'])))
    except BaseException as error:
        failure=dict(UTC=utc(),error=type(error).__name__,reason=str(error)[:2000],durable_pre_mutation_proof=durable,deleted_file_count=len(deleted),deleted_paths=deleted)
        json_new(out/'failure.json',failure)
        if publication_lease is not None:
            try:
                receipt_names=[('failure/'+p.name,p) for p in sorted(out.iterdir()) if p.is_file() and p.suffix not in ('.gz',)]
                archive_package(out,receipt_names,archive,'failure-receipt.tar.gz',store,resolve)
            except BaseException:pass
        raise
    finally:
        try:
            if publication_lease is not None:
                publication_registry.release(publication_lease['token'],note='Closed bounded NAS proof and receipt publication for approved exact cache cleanup')
        finally:
            registry.release(lease['token'],note='Closed Root-approved exact two-cache cleanup; receipt retained; no native execution')

if __name__=='__main__':main()
