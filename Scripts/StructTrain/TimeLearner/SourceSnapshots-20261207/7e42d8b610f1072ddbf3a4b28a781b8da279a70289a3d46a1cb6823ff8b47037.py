"""Thin production collector wrapper for the SAME closed Elder Train only."""
from pathlib import Path, PurePosixPath
import datetime, hashlib, json, os, signal, sqlite3, stat, subprocess, sys, threading, time
sys.dont_write_bytecode=True
os.environ.update(PYTHONDONTWRITEBYTECODE='1',GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',
    GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='core.preloadIndex',GIT_CONFIG_VALUE_0='false',
    GIT_CONFIG_KEY_1='index.threads',GIT_CONFIG_VALUE_1='1')
C=Path(__file__).parent
def load(p):return json.loads(Path(p).read_bytes())
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args]).decode().strip()
def write(p,v):
    raw=(json.dumps(v,indent=2,allow_nan=False)+'\n').encode()
    with Path(p).open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def proc(pid):
    p=Path('/proc')/str(pid)
    try:
        s=(p/'stat').read_text().rsplit(') ',1)[1].split()
        return dict(pid=pid,present=True,start_ticks=s[19],state=s[0],cmdline=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace'))
    except FileNotFoundError:return dict(pid=pid,present=False)
def quantity_available(path):
    c=sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True,timeout=10)
    try:
        c.execute('BEGIN');m=dict(c.execute('SELECT key,value FROM metadata'));cap=json.loads(m['capacity'])
        held=[json.loads(r[0]) for r in c.execute("SELECT demands FROM leases WHERE state='held'")]
        return {k:cap[k]-sum(x[k] for x in held) for k in cap}
    finally:c.close()
def main():
    q=load(C/'request.json');O=Path(q['root_output']);S=Path(q['data_stage']);A=Path(q['actor']);N=Path(q['native_source']);D=Path(q['data_root']);NAS=Path(q['archive_root'])
    allowed=os.sched_getaffinity(0);assert allowed;os.sched_setaffinity(0,{min(allowed)})
    cg=Path('/proc/self/cgroup').read_text();cgdir=Path('/sys/fs/cgroup')/cg.strip().split('::',1)[1].lstrip('/')
    limits={n:(cgdir/n).read_text().strip() for n in ('memory.max','memory.swap.max','pids.max','cgroup.controllers')}
    assert limits['memory.max']=='1073741824' and limits['memory.swap.max']=='0' and limits['pids.max']=='16'
    owner=dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),invocation_id=os.environ['INVOCATION_ID'],cgroup=cg,limits=limits,affinity=sorted(os.sched_getaffinity(0)))
    write(O/'owner.json',owner)
    assert git(C,'status','--porcelain','--untracked-files=all')==''
    control_head=git(C,'rev-parse','HEAD')
    assert A.resolve(strict=True)==A and git(A,'rev-parse','--show-toplevel')==str(A) and git(A,'rev-parse','HEAD')==q['actor_commit']
    assert git(A,'status','--porcelain','--untracked-files=all')==''
    for name,r in q['module_records'].items():
        p=A/'Scripts/StructTrain/TimeLearner'/name;assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
    from Scripts.StructTrain.TimeLearner.collector_provenance import frozen_digest
    from Scripts.StructTrain.TimeLearner.closed_native_collection import verify_closed_namespace
    from Scripts.StructTrain.TimeLearner.contained_process import inspect
    from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
    from Scripts.StructTrain.TimeLearner.git_source_projection import build_projection
    from Scripts.StructTrain.TimeLearner.external_archive import store,resolve
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes
    I=Path(q['frozen_input_root']);inv=load(I/'inventory.json');ns=load(I/'native-source-namespace.json');case=Path(q['case_root'])
    assert q['prior_input_records']['native-source-namespace.json']['sha256']==inv['source_namespace_record']['sha256']=='ab01620896b1aeb420a727624005afbf2c6b7fd10729db580a2c8a716e8f2208'
    assert len(ns)==5261 and sum(r['size'] for r in ns.values())==51859506
    assert inv['native_source_closure']['root']['head']=='d21f856a60f2c2d492a49418a95b133956070141'
    assert inv['native_source_closure']['Libraries/Nmsdk-PulseLib']['head']=='6823c0a16ced411c2568fb644bf88656cc826bec'
    assert case==Path(inv['native_base']).parent and case.is_dir() and not S.exists()
    marker=load(D/'data.root.json');assert marker['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3' and marker['not_an_archive_root_alias']
    mb=(NAS/'archive.root.json').read_bytes();assert len(mb)==339 and hashlib.sha256(mb).hexdigest()=='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189'
    assert all(not p.is_symlink() for p in (D,NAS,S,*S.parents))
    for name,r in q['inputs'].items():
        p=C/name;assert p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
    def checked(p,r):
        a=frozen_digest(Path(p),q['maximum_file_bytes'])
        assert a['bytes']==r.get('bytes',r.get('size')) and a['sha256']==r['sha256'],str(p)
        return dict(bytes=a['bytes'],sha256=a['sha256'])
    for name,r in q['prior_input_records'].items():checked(I/name,r)
    checked(q['coordinator_pack']['path'],q['coordinator_pack'])
    checked(q['Python_actor_pack']['path'],q['Python_actor_pack'])
    primary_headroom=quantity_available(q['primary_registry']);volume_headroom=quantity_available(q['volume_registry'])
    assert primary_headroom['memory_bytes']>=q['memory_bytes']
    assert volume_headroom['disk_bytes']>=q['maximum_data_new_bytes']
    memory=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
    assert memory>=4*1024**3
    local=Reservations.open_existing(Path(q['io_registry']));volume=Reservations.open_existing(Path(q['volume_registry']));publication=Reservations.open_existing(Path(q['publication_registry']))
    localscope=[dict(path=str(C),access='read'),dict(path=str(O),access='write'),dict(path=str(case),access='read'),dict(path=str(A),access='read'),dict(path=str(N),access='read'),dict(path=str(NAS),access='read'),dict(path=inv['control_Git']['path'],access='read'),dict(path=str(I),access='read'),dict(path=q['prior_root_output'],access='read'),dict(path=q['prior_data_stage'],access='read')]
    for p in sorted({str(Path(r['path']).parent) for r in q['extra_records']+inv['loaded_runtime_files']+[inv['runtime_contract']['compiler'],inv['runtime_contract']['app_ini']]}):
        if not any(Path(p).is_relative_to(Path(x['path'])) for x in localscope):localscope.append(dict(path=p,access='read'))
    leases=[];stopping=threading.Event();monitor=None;published=False
    def guard():
        assert _allocated_output_bytes(C)+_allocated_output_bytes(O)<=q['maximum_root_new_bytes'],'own root output cap'
        rootfs=os.statvfs(O);assert rootfs.f_bavail*rootfs.f_frsize>=q['minimum_root_free_bytes'],'root free floor'
        v=os.statvfs(D);assert v.f_bavail*v.f_frsize>=q['minimum_data_free_bytes'],'Data2 free floor'
        if S.exists():assert _allocated_output_bytes(S)<=q['maximum_data_new_bytes'],'Data2 new output cap'
        v=os.statvfs(NAS);assert v.f_bavail*v.f_frsize>=q['minimum_NAS_free_bytes'],'NAS free floor'
    try:
        guard()
        write(O/'headroom.json',dict(UTC=now(),primary_available=primary_headroom,Data2_available=volume_headroom,OS_memory_available=memory,
            root_free=os.statvfs(O).f_bavail*os.statvfs(O).f_frsize,Data2_free=os.statvfs(D).f_bavail*os.statvfs(D).f_frsize,NAS_free=os.statvfs(NAS).f_bavail*os.statvfs(NAS).f_frsize))
        leases.append((local,local.reserve(q['job_id'],localscope,ttl_seconds=q['maximum_wall_seconds'],demands=dict(slots=1,memory_bytes=q['memory_bytes'],disk_bytes=q['maximum_root_new_bytes']))))
        leases.append((volume,volume.reserve(q['job_id']+'-Data2',[dict(path=str(S),access='write')],ttl_seconds=q['maximum_wall_seconds'],demands=dict(disk_bytes=q['maximum_data_new_bytes']))))
        leases.append((publication,publication.reserve(q['job_id']+'-NAS',[dict(path=str(NAS),access='write')],ttl_seconds=q['maximum_wall_seconds'])))
        write(O/'reservations.json',[dict(database=str(reg.path),lease=value) for reg,value in leases])
        S.mkdir()
        def onlimit(signum,frame):raise RuntimeError('owned archive resource guard: '+monitor_error[0])
        signal.signal(signal.SIGTERM,onlimit);monitor_error=[]
        def watch():
            while not stopping.wait(2):
                try:guard()
                except BaseException as e:
                    monitor_error.append(str(e));os.kill(os.getpid(),signal.SIGTERM);return
        monitor=threading.Thread(target=watch,daemon=True);monitor.start()
        def sdk_namespace():
            observed={}
            for d,dirs,files in os.walk(N,followlinks=False):
                dirs[:]=[n for n in dirs if n!='.git']
                for name in dirs:assert not (Path(d)/name).is_symlink()
                for name in files:
                    if name=='.git':continue
                    p=Path(d)/name;assert not p.is_symlink();r=file_record(p)
                    observed[p.relative_to(N).as_posix()]=dict(size=r['size'],sha256=r['sha256'])
            return observed
        assert source_closure(N)==inv['native_source_closure'];assert sdk_namespace()==ns
        case_rows=list(inv['native_artifact_records'])+[inv['execution_record']]+inv['original_process_files']+q['extra_case_records']
        declarations=[dict(root=str(case),relative_path=Path(r['path']).relative_to(case).as_posix(),expected_bytes=r.get('bytes',r.get('size')),expected_sha256=r['sha256']) for r in case_rows]
        assert len(declarations)==976 and len({r['relative_path'] for r in declarations})==976
        assert inv['native_artifacts_count']==952 and inv['native_artifact_bytes']==2218946281
        binding_path=case/'process/contained/owned-unit.json';assert any(r['path']==str(binding_path) for r in case_rows)
        binding=load(binding_path);before=inspect(binding_path.parent);assert before['binding']==binding and before['all_processes_closed']
        verify_closed_namespace(case,declarations,{})
        sources={'case/'+r['relative_path']:case/r['relative_path'] for r in declarations}
        for r in inv['loaded_runtime_files']:
            checked(r['path'],r);sources['actual-loaded-runtime/'+r['path'].lstrip('/')]=Path(r['path'])
        actual=load(case/'process/loaded-files.json')
        assert sorted(actual,key=lambda r:r['path'])==sorted(inv['loaded_runtime_files'],key=lambda r:r['path'])
        for role,r in [('compiler',inv['runtime_contract']['compiler']),('app-ini',inv['runtime_contract']['app_ini'])]:
            checked(r['path'],r);sources['runtime-extra/'+role+'/'+Path(r['path']).name]=Path(r['path'])
        for r in q['extra_records']:
            checked(r['path'],r);sources['context/'+r['path'].lstrip('/')]=Path(r['path'])
        controls=Path(inv['control_Git']['path']);assert git(controls,'rev-parse','HEAD')==inv['control_Git']['HEAD'] and git(controls,'status','--porcelain','--untracked-files=all')==''
        for r in inv['original_control_files']:
            checked(r['path'],r);sources['original-controls/'+Path(r['path']).name]=Path(r['path'])
        reuse=load(C/'actor-physical-and-reuse.json')
        original_bundle=Path(reuse['prior_original_controls_bundle']['path'])
        checked(original_bundle,reuse['prior_original_controls_bundle'])
        sources['Git/original-controls.bundle']=original_bundle
        projections={};closure=inv['native_source_closure'];groups={name:[] for name in closure}
        for name in ns:
            module=max((m for m in closure if m!='root' and name.startswith(m+'/')),key=len,default='root')
            groups[module].append(name if module=='root' else name[len(module)+1:])
        assert reuse['prior_archive_absent'] is True
        assert not (Path(q['prior_data_stage'])/'portable').exists()
        previous={r['index']:r for r in reuse['prior_native_projections']}
        for i,(name,selected_files) in enumerate(groups.items()):
            row=previous[i];checked(row['manifest']['path'],row['manifest']);checked(row['pack']['path'],row['pack'])
            projection=load(row['manifest']['path']);assert projection['commit']==closure[name]['head']
            assert projection['selected_files']==len(selected_files)
            for relative in selected_files:
                physical=relative if name=='root' else name+'/'+relative;r=projection['inventory'][relative]
                assert r['bytes']==ns[physical]['size'] and r['sha256']==ns[physical]['sha256']
            projections[name]=dict(files=len(selected_files),pack=projection['pack'],reused_closed_preparation=True)
            sources['Git/native-sdk/'+str(i)+'.pack']=Path(row['pack']['path'])
            sources['Git/native-sdk/'+str(i)+'.json']=Path(row['manifest']['path'])
        py=load(C/'Python-actor-physical-projection.json')
        assert py['commit']==q['actor_commit'] and py['pack']['sha256']==q['Python_actor_pack']['sha256']
        actual_python={p.relative_to(A).as_posix():p for p in (A/'Scripts').rglob('*') if p.is_file()}
        selected={n:r for n,r in py['inventory'].items() if n.startswith('Scripts/')}
        assert len(selected)==931 and set(actual_python)==set(selected)==set(reuse['actor_scripts'])
        for name,p in actual_python.items():
            r=selected[name];checked(p,r);assert dict(bytes=r['bytes'],sha256=r['sha256'])==reuse['actor_scripts'][name]
            sources['Python-actor/'+name]=p
        sources['Git/Python-actor.pack']=Path(q['Python_actor_pack']['path'])
        sources['Git/Python-actor.json']=C/'Python-actor-physical-projection.json'
        for name in git(I,'ls-tree','-rz','--name-only','HEAD').split('\0'):
            if name:sources['prior-archive-attempt/fr1753/controls/'+name]=I/name
        for name in ('control.bundle','dispatch.json','owner.json','reservations.json','headroom.json','failure.json'):
            sources['prior-archive-attempt/fr1753/runtime/'+name]=Path(q['prior_root_output'])/name
        for name in ns:sources['native-SDK/'+name]=N/name
        sources['Git/coordinator-Root90.pack']=Path(q['coordinator_pack']['path'])
        for name in git(C,'ls-tree','-rz','--name-only','HEAD').split('\0'):
            if name:sources['archive-controls/'+name]=C/name
        sources['Git/archive-controls.bundle']=O/'control.bundle'
        for name in ('owner.json','reservations.json','headroom.json','dispatch.json'):
            sources['archive-runtime/'+name]=O/name
        pre=write(S/'pre-collection.json',dict(UTC=now(),owner=owner,control_commit=control_head,case_closure=before,
            native_source_closure=closure,native_source_namespace_files=len(ns),native_source_namespace_bytes=sum(r['size'] for r in ns.values()),
            native_source_Git_projections=projections,Python_actor_selected_files=len(selected),actual_loaded_runtime_files=len(inv['loaded_runtime_files']),
            baseline=proc(1384656),parent=proc(4001340),global_NAS_quantity=False,scientific_verdict=None))
        sources['archive-metadata/pre-collection.json']=S/'pre-collection.json'
        expanded=sum(p.stat().st_size for p in sources.values());assert expanded<q['maximum_expanded_bytes']
        guard();print(json.dumps(dict(stage='production_portable_collection',files=len(sources),expanded_bytes=expanded)),flush=True)
        bundle=create_native_bundle(sources,S/'portable',dictionary_bytes=32*1024**2,deduplicate_content=True)
        assert bundle['expanded_bytes']==expanded and bundle['archive_bytes']<=q['maximum_archive_bytes']
        package_record=q['package_file_record']
        package_member='case/'+Path(package_record['path']).relative_to(case).as_posix()
        assert bundle['members'][package_member]==dict(bytes=package_record['bytes'],sha256=package_record['sha256'])
        verify_closed_namespace(case,declarations,{})
        after=inspect(binding_path.parent);assert after['binding']==binding and after['all_processes_closed']
        assert source_closure(N)==closure and sdk_namespace()==ns
        assert git(A,'rev-parse','HEAD')==q['actor_commit'] and git(A,'status','--porcelain','--untracked-files=all')==''
        assert git(controls,'rev-parse','HEAD')==inv['control_Git']['HEAD'] and git(controls,'status','--porcelain','--untracked-files=all')==''
        guard()
        proof=dict(kind='timelearner_Elder_closed_Train_byte_collection',schema_version=1,UTC=now(),source_originals_rewritten=False,
            original_case=str(case),original_native_trials=299,original_native_artifacts=952,original_native_artifact_bytes=2218946281,
            all_case_files=976,case_closed_before=before,case_closed_after=after,native_source_closure=closure,
            native_source_namespace_SHA=q['prior_input_records']['native-source-namespace.json']['sha256'],physical_SDK_files=len(ns),actual_loaded_files=26,
            expanded_bytes=bundle['expanded_bytes'],unique_content_bytes=bundle['unique_content_bytes'],archive_bytes=bundle['archive_bytes'],archive_sha256=bundle['archive_sha256'],
            bundle_members=len(bundle['members']),original_outcome='budget_exhausted',original_reason='native_training_time_budget_exhausted',validity='pending_full_primary_audit',
            no_new_Train=True,no_Test=True,full_primary_audit=False,scientific_verdict=None,global_NAS_quantity=False,
            auxiliary_CLI_loaded_maps='unknown where original records did not capture them; actual26 main-native files retained',owner=owner,control_commit=control_head,
            baseline=proc(1384656),parent=proc(4001340))
        write(S/'collection-proof.json',proof)
        paths={'primary':S/'portable/primary.tar.xz','bundle':S/'portable/bundle.json','proof':S/'collection-proof.json'}
        assert sum(p.stat().st_size for p in paths.values())<=q['maximum_NAS_new_bytes']
        refs={}
        for name,p in paths.items():
            guard();space=os.statvfs(NAS);assert space.f_bavail*space.f_frsize>=q['minimum_NAS_free_bytes']+p.stat().st_size
            ref=store(p,root=NAS);assert resolve(ref,root=NAS).stat().st_size==p.stat().st_size;refs[name]=ref
        catalog=dict(kind='timelearner_Elder_ClassicRs_closed_Train_full_primary_archive',schema_version=1,UTC=now(),objects=refs,
            collection=proof,member_count=len(bundle['members']),source_originals_preserved=True,released=False,full_scientific_acceptance=False,
            canonical_source_initial_state_member='case/native/initial-state.json',actual_model_revision='b1257b5e423d6654dec2af0a22ad953fc8f37f2c6db8c96a26c461c7eaca2a7e',
            historical_model_revision='c49b6bea814780ef26e6dad9d00522448e24ab159d80599e678fe7c6281a056a',full_primary_audit_pending=True,
            independent_M40_byte_readback_pending=True,baseline_and_parent_unchanged_by_collector=True,global_NAS_quantity=False)
        target=NAS/q['catalog_relative'];assert target.parent.is_dir() and not target.exists();record=write(target,catalog)
        # Catalog content identity is exact; CIFS metadata identity is not a primary-file guard.
        assert hashlib.sha256(target.read_bytes()).hexdigest()==record['sha256']
        write(O/'result.json',dict(completed=True,catalog=record,objects=refs,proof=proof,Data2_stage=str(S),lease_release='Verify actual SQL released externally after closure'))
        published=True;print(json.dumps(dict(stage='archive_published',catalog=record,objects=refs)),flush=True)
    except BaseException as error:
        write(O/'failure.json',dict(UTC=now(),error=type(error).__name__,reason=str(error)[:3000],archive_published=published,source_originals_rewritten=False,no_new_Train=True))
        raise
    finally:
        stopping.set()
        if monitor is not None:monitor.join(timeout=5)
        errors=[]
        for reg,lease in reversed(leases):
            try:reg.release(lease['token'],note='Closed owned same-Train archival collector; originals/live baseline untouched; no native execution')
            except BaseException as error:errors.append(error)
        if errors:raise errors[0]

if __name__=='__main__':main()
