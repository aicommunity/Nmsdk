"""Build and compare isolated baseline/candidate observer SDKs on one worker."""
from pathlib import Path
import os,sys,json,subprocess,threading,time,traceback,shutil,hashlib,importlib.util,signal,shlex
sys.dont_write_bytecode=True
def require(value,reason):
    if not value:raise ValueError(reason)
def load(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p).resolve(strict=True);h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
    return dict(path=str(p),size=p.stat().st_size,sha256=h.hexdigest())
def write(p,v):
    with Path(p).open('x',encoding='utf-8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def main(request):
    C=Path(request).resolve(strict=True).parent;q=load(C/'request.json');B=Path(q['base']);O=B/'readbacks'/q['job_id'];A=Path(q['actor'])
    require(sys.platform=='linux'and q['kind']=='timelearner_owned_physical_snapshot_sdk'and q['schema_version']==1 and B==Path('/home/user/Nmsdk-experiments')and C==B/'requests'/q['job_id']and not O.exists(),'observer_pair_owned_scope')
    require(record(__file__)['sha256']==q['worker_sha256'],'observer_pair_worker_changed')
    group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].lstrip('/')
    require((group/'memory.max').read_text().strip()==str(q['controller_memory_bytes'])and(group/'memory.swap.max').read_text().strip()=='0','observer_pair_controller_kernel_limit')
    sys.path.insert(0,str(A))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,ReservationError,coalesce_resource_requests
    from Scripts.StructTrain.TimeLearner.owned_python_job import _allocated_output_bytes,_source_snapshot
    from Scripts.StructTrain.TimeLearner.runtime import source_closure,snapshot
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,_environment
    from Scripts.StructTrain.TimeLearner.contained_process import inspect,stop
    O.mkdir();log=(O/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
    write(O/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),unit=q['unit']))
    pool=Reservations.open_existing(B/'resource-reservations.sqlite3');lease=None;done=threading.Event();errors=[];watcher=None;child=None;begun=time.monotonic();admitted=[None];native_groups=[]
    scopes=[O]
    for label,v in q['variants'].items():
        sdk=Path(v['source']);build=Path(v['build']);rt=Path(v['runtime'])
        require(sdk.parent==Path('/home/user/Nmsdk-operators')and build.parent==rt.parent==Path('/home/user/Nmsdk-builds')/q['job_id']/label,'observer_pair_variant_path')
        scopes.extend([sdk,build,rt])
    require(all(p.is_absolute()and not p.is_symlink()and p.resolve()==p and(p==O or not p.exists())for p in scopes)and
        all(not x.is_relative_to(y)and not y.is_relative_to(x)for i,x in enumerate(scopes)for y in scopes[i+1:]),'observer_pair_scopes_overlap_or_exist')
    try:
        capacity=pool.inspect()['capacity']
        require(capacity['slots']>=1 and q['maximum_output_bytes']<=capacity['disk_bytes']and q['controller_memory_bytes']+q['native_memory_bytes']<=capacity['memory_bytes'],'physical_snapshot_declared_capacity_unrepresentable')
        actor_before=_source_snapshot(A,q['actor_commit'])
        for name,digest in q['assets'].items():require(record(C/name)['sha256']==digest,'observer_pair_asset_changed:'+name)
        for r in q['bound_inputs']:require(record(r['path'])==r,'observer_pair_input_changed:'+r['path'])
        waiting=time.monotonic();prior=Path(q['predecessor_output'])
        while True:
            require(not(C/'cancel.request').exists()and time.monotonic()-waiting<q['maximum_wait_seconds'],'physical_snapshot_wait_limit_or_cancel')
            require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'physical_snapshot_wait_disk_floor')
            mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
            require(mem>=pool.inspect()['capacity']['memory_bytes']+q['controller_memory_bytes']+3*1024**3,'physical_snapshot_waiter_host_headroom')
            if(prior/'terminal.json').is_file()or(prior/'failure.json').is_file():
                s=dict(l.split('=',1)for l in subprocess.check_output(['systemctl','--user','show',q['predecessor_unit'],'-p','MainPID','-p','InvocationID'],text=True).splitlines())
                require(s['InvocationID']in('',q['predecessor_invocation_id']),'physical_snapshot_predecessor_unit_reused')
                if s['MainPID']=='0'and pool.inspect()['reserved']['slots']==0:break
            pending=O/'progress.pending.json';write(pending,dict(stage='waiting-for-closed-scientific-predecessor',new_Native_calls=0));os.replace(pending,O/'progress.json')
            time.sleep(10)
        require(shutil.disk_usage(B).free>=q['minimum_free_bytes']+q['maximum_output_bytes'],'observer_pair_disk_admission')
        mem=int(next(l.split()[1]for l in Path('/proc/meminfo').read_text().splitlines()if l.startswith('MemAvailable:')))*1024
        require(mem>=q['controller_memory_bytes']+q['native_memory_bytes']+3*1024**3,'observer_pair_memory_admission')
        resources=coalesce_resource_requests([dict(path=str(p),access=a)for p,a in [(A,'read'),(C,'read'),(Path(q['old_packet_root']),'read'),(Path(q['gtest_source']),'read'),(prior,'read'),*[(p,'write')for p in scopes]]])
        while lease is None:
            try:lease=pool.reserve(q['job_id'],resources,ttl_seconds=1200,demands=dict(slots=1,memory_bytes=q['controller_memory_bytes']+q['native_memory_bytes'],disk_bytes=q['maximum_output_bytes']))
            except ReservationError as e:
                if str(e)not in('reservation_capacity_exhausted','reservation_resource_conflict'):raise
                require(time.monotonic()-waiting<q['maximum_wait_seconds']and not(C/'cancel.request').exists(),'observer_pair_reservation_wait_limit');time.sleep(5)
        write(O/'reservation.json',lease);admitted[0]=time.monotonic()
        def guard():
            require(not errors,'observer_pair_monitor_errors:'+repr(errors))
            require(not(C/'cancel.request').exists(),'observer_pair_cancelled')
            require(time.monotonic()-admitted[0]<q['maximum_active_seconds'],'observer_pair_active_wall_limit')
            require(shutil.disk_usage(B).free>=q['minimum_free_bytes'],'observer_pair_jump32GiB_floor')
            require(sum(_allocated_output_bytes(p)for p in scopes if p.exists())<=q['maximum_output_bytes'],'observer_pair_unsqueezed_output_limit')
            pool.heartbeat(lease['token'],ttl_seconds=1200)
        def watch():
            while not done.wait(5):
                try:guard()
                except BaseException as e:
                    if not errors:errors.append(repr(e))
                    if child is not None and child.poll()is None:child.terminate()
                    for g in native_groups:
                        if(g/'request.json').exists()and not inspect(g)['all_processes_closed']:stop(g)
        watcher=threading.Thread(target=watch,daemon=True);watcher.start()
        def command(out,label,args,seconds,cwd):
            nonlocal child
            guard();write(out/(label+'-command.json'),list(map(str,args)));start=time.monotonic()
            with(out/(label+'.log')).open('xb')as stream:
                child=subprocess.Popen(list(map(str,args)),cwd=cwd,stdout=stream,stderr=subprocess.STDOUT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0','TMPDIR':str(out/'tmp')})
                while child.poll()is None:
                    guard();require(time.monotonic()-start<seconds,'observer_pair_command_timeout:'+label);time.sleep(1)
                rc=child.returncode;child=None
            write(out/(label+'-result.json'),dict(returncode=rc,wall_seconds=time.monotonic()-start));require(rc==0,'observer_pair_command_failed:'+label)
        spec=importlib.util.spec_from_file_location('observer_pair_source_restore',C/'git_source_restore.py');restore=importlib.util.module_from_spec(spec);spec.loader.exec_module(restore)
        old=load(q['old_declaration']['path']);variant_results={}
        def namespace(root):
            found={}
            for directory,dirs,names in os.walk(root):
                dirs[:]=[d for d in dirs if d!='.git']
                for name in names:
                    if name=='.git':continue
                    path=Path(directory)/name;require(not path.is_symlink(),'observer_pair_source_alias');r=record(path);found[path.relative_to(root).as_posix()]=dict(bytes=r['size'],sha256=r['sha256'])
            return found
        def dependency_inventory():
            root=Path(q['gtest_source']);return {p.relative_to(root).as_posix():{k:v for k,v in record(p).items()if k!='path'}for p in root.rglob('*')if p.is_file()and'.git'not in p.relative_to(root).parts}
        dependencies=dependency_inventory();require(dependencies,'observer_pair_missing_GTest')
        for label,v in q['variants'].items():
            out=O/label;out.mkdir();(out/'tmp').mkdir();sdk=Path(v['source']);build=Path(v['build']);runtime=Path(v['runtime']);expected={};receipts=[]
            for row in old['variants']['candidate']:
                relative=row['relative'];projection=load(C/v['root_projection'])if relative=='root'else(load(C/v['pulse_projection'])if relative=='Libraries/Nmsdk-PulseLib'and v.get('pulse_projection')else row['projection'])
                packets=C if relative=='root'or relative=='Libraries/Nmsdk-PulseLib'and v.get('pulse_projection')else Path(q['old_packet_root'])
                dest=sdk if relative=='root'else sdk/relative;receipts.append(dict(relative=relative,result=restore.restore_repository(dest,projection,packets)))
                prefix=''if relative=='root'else relative+'/'
                expected.update({prefix+n:{k:r[k]for k in('bytes','sha256')}for n,r in projection['inventory'].items()if restore.selected(n,projection['prefixes'])});guard()
            require(namespace(sdk)==expected,'observer_pair_materialized_namespace');closure=source_closure(sdk)
            require(closure['root']['head']==v['root_commit']and closure['Libraries/Nmsdk-PulseLib']['head']==v['pulse_commit'],'observer_pair_wrong_SDK_commits')
            write(out/'source-before.json',closure);write(out/'source-inventory.json',expected);write(out/'source-restore.json',receipts)
            options={**q['configure_options'],'NMSDK_DEPLOY_ROOT':str(runtime),'NMSDK_RESOURCE_ROOT':str(sdk/'Bin')}
            args=[q['cmake'],'-S',sdk,'-B',build,'-G','Unix Makefiles',*['-D'+k+'='+val for k,val in options.items()]]
            command(out,'configure',args,1800,sdk)
            actual={l.split('=',1)[0].split(':',1)[0]:l.split('=',1)[1]for l in(build/'CMakeCache.txt').read_text().splitlines()if not l.startswith(('#','//'))and'='in l and':'in l.split('=',1)[0]}
            require(all(actual.get(k)==val for k,val in options.items()if k!='CMAKE_MAKE_PROGRAM'),'observer_pair_configure_option_changed')
            require(record(actual['CMAKE_MAKE_PROGRAM'])['sha256']==q['make_wrapper_sha256'],'observer_pair_make_wrapper_changed')
            write(out/'effective-options.json',{k:actual[k]for k in options})
            compile_rows=load(build/'compile_commands.json');syntax_results=[]
            for index,name in enumerate(q['syntax_units']):
                matches=[row for row in compile_rows if Path(row['file']).resolve()==sdk/name]
                require(bool(matches),'physical_snapshot_compile_unit_missing:'+name)
                for number,row in enumerate(matches):
                    original=row.get('arguments')or shlex.split(row['command']);args=[];skip=False
                    for argument in original:
                        if skip:skip=False;continue
                        if argument in ('-o','-MF','-MT','-MQ'):skip=True;continue
                        if argument in ('-c','-MD','-MMD','-MP'):continue
                        args.append(argument)
                    require(not skip and '-c'in original and str(sdk/name)in args,'physical_snapshot_compile_command_scope')
                    command(out,'syntax-'+str(index)+'-'+str(number),[*args,'-fsyntax-only'],1200,Path(row['directory']))
                    syntax_results.append(dict(source=name,variant=number,returncode=0))
            write(out/'syntax-readback.json',dict(translation_units=q['syntax_units'],checks=syntax_results,full_build_or_native_tests_confirmed=False))
            command(out,'compile',[q['cmake'],'--build',build,'--target','NeuroModelerConsole','Test_PulseLib_StorageComponents','--parallel','2'],21600,sdk)
            require(source_closure(sdk)==closure and namespace(sdk)==expected and dependency_inventory()==dependencies,'observer_pair_sources_changed_by_build')
            loader={**q['loader_environment']}
            search=[p for p in loader.get('LD_LIBRARY_PATH','').split(':')if p and p!=q['old_runtime_directory']]
            loader['LD_LIBRARY_PATH']=':'.join([str(runtime),*search])
            with _environment({key:loader.get(key)for key in['LD_LIBRARY_PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM']}):
                manifest=snapshot(sdk,runtime/'Test_PulseLib_StorageComponents',runtime/'NeuroModelerConsole.ini',build/'CMakeCache.txt')
            for library in manifest['resolved_libraries']:
                path=Path(library['path'])
                if path.name.startswith(('libNmsdk','libRdk','librdk')):require(path.is_relative_to(runtime),'observer_pair_project_library_from_other_runtime:'+str(path))
            write(out/'test-runtime.json',manifest)

            from Scripts.StructTrain.TimeLearner.native_test_environment import ARTIFACT_ENVIRONMENT
            test=dict(kind='timelearner_native_test_gate',schema_version=6,runtime_manifest=str(out/'test-runtime.json'),source_root=str(sdk),expected_test_ids=q['expected_test_ids'],maximum_wall_seconds=1800,asan_options='',cooperative_runtime_capture=True,process_limits=dict(memory_bytes=q['native_memory_bytes'],tasks=128),data_inputs=[],artifact_directories={key:'artifact-'+str(i)for i,key in enumerate(sorted(ARTIFACT_ENVIRONMENT))})
            write(out/'test-specification.json',test);native_groups.append(out/'native-gate/process/contained');guard();result=run_native_gate(out/'test-specification.json',out/'native-gate')
            require(result['execution']=='completed'and result['validity']=='valid'and result['assertion_status']=='passed'and result['inventory']['observed']==len(q['expected_test_ids']),'terminal_fixture_actual_tests_failed')
            artifacts=out/'native-gate/native';proofs=[]
            for topology in ('Classic','Branch'):
                for frequency in (2000,20000):
                    for normalization in ('N0','N1'):
                        stem='physical-snapshot-'+topology+'-'+str(frequency)+'-'+normalization
                        rows={role:record(artifacts/(stem+'-'+role+'.json'))for role in ('solo','recognition','candidate')}
                        solo=load(rows['solo']['path']);require(solo['schema_version']==4 and solo['certificate']is None and solo['capture_record']['training_outcome']=='external_stop','physical_snapshot_fixture_scope')
                        proofs.append(dict(profile=stem,files=rows))
            command(out,'python-reader',['/usr/bin/python3','-B',C/'reader.py',sdk,artifacts,out/'python-reader.json'],1800,sdk)
            reader=load(out/'python-reader.json');require(reader['testsRun']==5 and reader['errors']==reader['failures']==reader['skipped']==0,'physical_snapshot_python_reader_not_passed')
            require(source_closure(sdk)==closure and namespace(sdk)==expected and dependency_inventory()==dependencies,'terminal_fixture_source_or_dependencies_changed');guard()
            variant_results[label]=dict(source=closure,runtime_fingerprint=manifest['runtime_fingerprint'],native_gate=record(out/'native-gate/result.json'),junit=record(out/'native-gate/native.xml'),proofs=proofs)
            write(out/'terminal.json',dict(execution='completed',validity='valid',observed_tests=len(q['expected_test_ids']),source_bytes_unchanged=True,all_groups_closed=inspect(native_groups[-1])['all_processes_closed'],new_Train=False))
        require(_source_snapshot(A,q['actor_commit'])==actor_before,'terminal_fixture_actor_changed')
        write(O/'terminal.json',dict(execution='completed',validity='valid',variants=variant_results,observed_tests=len(q['expected_test_ids']),source_bytes_unchanged=True,all_native_groups_closed=True,new_scientific_Train=False,whole_phase5_or_phase7_accepted=False,scientific_verdict=None))
    except BaseException as e:
        write(O/'failure.json',dict(reason=repr(e),traceback=traceback.format_exc(),monitor_errors=errors,no_automatic_Native_retry=True));raise
    finally:
        done.set()
        if watcher is not None:watcher.join(timeout=10)
        for g in native_groups:
            if(g/'request.json').exists()and not inspect(g)['all_processes_closed']:stop(g)
        if child is not None and child.poll()is None:
            child.terminate()
            try:child.wait(timeout=10)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=10)
        # Compilers are descendants in this exact owned controller cgroup.
        members=lambda:[int(v)for v in(group/'cgroup.procs').read_text().split()if int(v)!=os.getpid()]
        for sig in(signal.SIGTERM,signal.SIGKILL):
            for pid in members():
                try:
                    fd=os.pidfd_open(pid)
                    try:
                        current=Path('/sys/fs/cgroup')/Path('/proc',str(pid),'cgroup').read_text().strip().split(':',2)[2].lstrip('/')
                        if current==group:signal.pidfd_send_signal(fd,sig)
                    finally:os.close(fd)
                except ProcessLookupError:pass
            if members():time.sleep(1)
        if lease is not None and not members()and all(not(g/'request.json').exists()or inspect(g)['all_processes_closed']for g in native_groups):pool.release(lease['token'],note='Physical snapshot build, native tests and corpus reader closed; files retained.')
if __name__=='__main__':main(sys.argv[1])
