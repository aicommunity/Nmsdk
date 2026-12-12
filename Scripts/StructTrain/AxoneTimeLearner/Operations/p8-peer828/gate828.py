"""Execute the 24 declared AxoneLifecycle checks once under the Windows native gate."""
import ctypes, hashlib, os, shutil, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer828-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
GIB,MIB=support.GIB,support.MIB
need(P['kind']=='axone_P8_recovery_gate828' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=16200) and
     P['native_limits']==dict(maximum_wall_seconds=14400,maximum_memory_bytes=6*GIB,maximum_primary_bytes=128*MIB,
                              maximum_log_bytes=16*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.) and
     P['Native_allowed'] and not any(P[k] for k in ('compiler_allowed','new_claims_allowed','new_tickets_allowed',
        'scientific_TrainCal_allowed','automatic_retry_allowed')),'engineering_only')
ctx=support.PeerControl(828,Path(__file__),P,source_files=4)
C=support.C.parent
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SRC=C/'nmsdk-axone-sdks/p8-local810-01'
SDK=C/'nmsdk-axone-sdks/686dbaf1'
BUILD=C/'nmsdk-axone-builds/p8-local811-01'
BIN=D/'Runtime/p8-local811-01'
EXE=BIN/'Test_PulseLib_StorageComponents.exe'
OUT=D/'Reviews/p8-recovery828-01'
RUN=OUT/'runtime'
CASE=OUT/'checks'
def receipt(own,stage,folder):
    origin=support.C/f'p8-peer{stage}-aqua3060-01'
    prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/'+folder+'/'
    for name in ('verification.json','owner.json'):
        need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt_'+folder)
    proof=support.read(origin/'verification.json')
    need(support.natural(support.read(origin/'owner.json')) and proof['complete'],'closed_'+folder)
    return proof


def snapshot():
    rows=[]
    for p in SRC.rglob('*'):
        need(not p.is_symlink() and not p.is_junction(),'no_link')
        if p.is_file():
            b=p.read_bytes()
            h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            rows.append((p.relative_to(SRC).as_posix(),h))
    digest=hashlib.sha256(''.join(h+' '+p+'\n' for p,h in sorted(rows)).encode()).hexdigest()
    need(len(rows)==P['augmented_files'] and digest==P['augmented_namespace'],'pinned_sources')
    return P['namespace']



def qualify(build,assets,source,linked):
    need(build['before']==build['after']==source['namespace']==snapshot() and
         build['cache']==support.ref(BUILD/'CMakeCache.txt') and build['executable']==support.ref(EXE),
         'closed_build_inputs')
    need([support.record(BUILD/n)['sha256'] for n in ('CMakeCache.txt','build.ninja','CMakeFiles/rules.ninja')]==
         P['build_files'],'profile812')
    need([(q['label'],q['returncode']) for q in build['commands']]==[('configure',0),('compile',0)]
         and all(support.ref(q['log']['path'])==q['log'] for q in build['commands']),'compile_commands')
    logged=[l.split('\t')[3].replace('\\','/') for l in (BUILD/'.ninja_log').read_text().splitlines() if not l.startswith('#')]
    graph=(BUILD/'build.ninja').read_text().replace('\\','/').replace('$:',':')
    lib=BIN/'Lib.CMake/Nmsdk-PulseLib.core.lib'
    link,=[x for x in graph.split('\nbuild ') if x.startswith(EXE.as_posix()+': CXX_EXECUTABLE')]
    archive,=[x for x in graph.split('\nbuild ') if x.startswith(lib.as_posix()+': CXX_STATIC_LIBRARY')]
    need(lib.as_posix() in link.split('\n\n')[0] and lib.as_posix() in logged and EXE.as_posix() in logged,'link_chain')
    records=[]
    for name in ('NAxoneSegment','NPulseLibrary','AxoneLocalTraining','AxoneArborLocalSequence','Test_PulseLib_AxoneLocalTraining','Test_PulseLib_AxoneLifecycle'):
        obj,=[x for x in logged if x.endswith('/'+name+'.cpp.obj')]
        path=SRC/('Tests/Integration/Libraries' if name.startswith('Test_') else ('Libraries/Nmsdk-PulseLib/Core/TimeLearner' if name.startswith('Axone') else 'Libraries/Nmsdk-PulseLib/Core'))/(name+'.cpp')
        rule,=[x for x in graph.splitlines() if x.startswith('build '+obj+': CXX_COMPILER')]
        need(path.as_posix() in rule and obj in (link if name.startswith('Test_') else archive).splitlines()[0],
             'consumed_object_'+name)
        records.append(dict(source=support.ref(path),object=support.ref(BUILD/obj)))
    need(linked['link']==dict(records=records,archive=support.ref(lib),ninja_log=support.ref(BUILD/'.ninja_log'),
                            executable=support.ref(EXE)),'same_independently_verified_link')
    need(assets['execution_sdk']==str(SDK) and assets['compile_sdk']==SRC.name and not assets['executable_staged'],
         'separate_execution_sdk')
    files=dict(assets['staged_files'])
    need(len(files)==19 and files['NeuroModelerConsole.ini']['sha256']==support.record(BIN/'NeuroModelerConsole.ini')['sha256'],
         'ini_binding')
    files[EXE.name]=build['executable']
    RUN.mkdir(exist_ok=False)
    for name,record in files.items():
        need(Path(name).name==name and support.ref(record['path'])==record,'source_file')
        shutil.copyfile(record['path'],RUN/name)
        need(support.record(RUN/name)==support.record(record['path']),'verified_copy')
    return support.save(OUT/'compiled.json',dict(inputs=records,archive=support.ref(lib),executable=support.ref(EXE),
                        ninja_log=support.ref(BUILD/'.ninja_log'),build_namespace=build['after'],git=source['components']))


def memory():
    status=(ctypes.c_uint64*8)()
    status[0]=64
    need(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)),'memory_status')
    return status[2]


def worker():
    v=dict(complete=False,gate_invoked=False,assertions_passed=False,scientific_admission=False,
           scientific_training_performed=False,independent_Test_executed=False)
    try:
        own,_=ctx.declaration()
        extra=receipt(own,823,'p8-fixtures823-closed')
        need(extra['augmented_namespace']==P['augmented_namespace'] and extra['namespace']==P['namespace']
             and extra['augmented_files']==P['augmented_files']==4387 and extra['fixtures']==475 and
             extra['exe']==support.ref(EXE) and extra['tree']==support.ref(extra['tree']['path']),'fixture_binding')
        v.update(registration_namespace=extra['augmented_namespace'],fixture_tree=extra['tree'])
        v.update(producer_root=own['root_commit'],producer_bin=own['bin_commit'])
        linked=receipt(own,821,'p8-linked821-closed')
        proof=support.C/'p8-peer811-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-build811-failed/'
        for n,k in [('verification.json','original_proof'),('owner.json','original_owner')]:
            need((proof/n).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+n) and
                 support.record(proof/n)==linked[k],'negative_811_pinned')
        build=support.read(proof/'verification.json')
        need(not build['complete'] and linked['original_attempt_accepted'] is False and
             linked['original_owner_natural'] is False and linked['scope']==P['scope']+'_only' and
             linked['link']['executable']==build['executable'] and build['executable']['sha256']==P['linked_exe'],
             'preserved_failed_wrapper_and_post_link_recheck')
        v.update(compiler_helper_retired=False,original_descendants_terminated=True,qualification_stage=821)
        source=receipt(own,810,'p8-source810-closed')
        assets=receipt(own,813,'p8-assets813-closed')
        ids=assets['test_ids']
        need(len(ids)==len(set(ids))==P['count']==24 and all(s.startswith('AxoneLifecycle.') for s in ids)
             and sorted(s.split('.')[1] for s in ids if s.startswith('AxoneLifecycle.Recovery'))==
             sorted(P['required_new_tests']),'engineering_roster')
        prior=support.C/'p8-peer824-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-gate824-failed/'
        for n in ('verification.json','owner.json'):
            need((prior/n).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+n),'original_timeout_proof')
        owner=support.read(prior/'owner.json')
        failed=support.read(prior/'verification.json')
        prev=D/'Reviews/p8-recovery824-01/checks'
        process=prev/'native-gate/process'
        q=support.read(process/'result.json')
        spec=support.read(prev/'specification.json')
        need(not failed['complete'] and failed['gate']['assertion_status']=='not_assessed' and
             not failed['resource_report']['stop_requested'] and owner['all_processes_closed'] and
             owner['returncode']==1 and failed['process']==support.ref(process/'result.json') and
             q['all_processes_closed'] and q['execution']=='timeout' and q['returncode']==1460 and
             spec['expected_test_ids']==ids and spec['maximum_wall_seconds']==1200 and
             support.record(process/'stdout.log')['sha256']==P['previous_stdout_sha256'] and
             support.record(prev.parent/'runtime'/EXE.name)==support.record(EXE),'confirmed_timeout_same_binary')
        v.update(prior_timeout=failed['process'],prior_stdout=support.ref(process/'stdout.log'))
        need(memory()>=16*GIB and shutil.disk_usage(D).free>=265*GIB,'resource_reserve')
        OUT.mkdir(exist_ok=False)
        v['compiled']=qualify(build,assets,source,linked)
        for path,h in P['runner_sha256'].items():
            need(support.record(SDK/'Scripts/StructTrain'/path)['sha256']==h,'runner_'+path)
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,build_flags,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        historical=D/'Reviews/p8-dependency664-runtime-admission-01/runtime.json'
        need(support.record(historical)['sha256']==P['manifest_sha256'],'known_runner')
        old=support.read(historical)
        before=source_closure(SDK)
        need(before==old['source_closure'],'execution_sdk')
        backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')
        compiler=file_record(Path(build['tools'][2]['path']))
        need(backend==old['windows_backend'] and compiler==old['compiler'],'compiler_backend')
        flags=build_flags(BUILD/'CMakeCache.txt')
        flags.update(registration_namespace=P['augmented_namespace'],fixture_tree_sha256=extra['tree']['sha256'],role='recovery_lifecycle_engineering_only',compiled_test_root=source['components']['Root']['commit'],
            compiled_test_bin=source['components']['Bin']['commit'],compiled_library_basis_pulse=source['components']['Libraries/Nmsdk-PulseLib']['commit'],
            windows_backend_sha256=backend['sha256'],qt_conf_sha256=support.record(RUN/'qt.conf')['sha256'],
            compiled_evidence_sha256=v['compiled']['sha256'],materialized_namespace=P['namespace'],
            admission_controller_sha256=support.record(__file__)['sha256'])
        manifest=dict(schema_version=2,source_closure=before,windows_source_root=str(SDK),executable=file_record(RUN/EXE.name),
            app_ini=file_record(RUN/'NeuroModelerConsole.ini'),compiler=compiler,build_flags=flags,
            resolved_libraries=[file_record(p) for p in sorted(RUN.glob('*.dll'))],loaded_process_files=None,
            windows_backend=backend,runtime_auxiliary_files={'qt.conf':file_record(RUN/'qt.conf')},
            loader_environment=dict(PATH=str(RUN)+';'+str(support.GIT.parent)+r';C:\Windows\System32',
                                    QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest)
        manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        verify_runtime(manifest)
        v['runtime']=support.save(OUT/'runtime.json',manifest)
        pinned={p:file_record(p) for p in RUN.iterdir()}
        need(len(pinned)==20 and len(manifest['resolved_libraries'])==17,'runtime_inventory')
        CASE.mkdir(exist_ok=False)
        guard=OutputBudgetGuard(CASE,CASE/'resource-cancel.json',P['native_limits'])
        support.save(CASE/'preflight.json',dict(output=guard.preflight(),available_bytes=memory()))
        def monitor(sample):
            previous=guard.samples
            guard(sample)
            if guard.samples!=previous and guard.first_stop is None:
                available=memory()
                if available<2*GIB:guard._stop('minimum_available_physical_memory',dict(available_bytes=available),sample)
        specification=dict(kind='timelearner_native_test_gate',schema_version=7,runtime_manifest=str(OUT/'runtime.json'),
            source_root=str(SDK),expected_test_ids=ids,maximum_wall_seconds=14400,asan_options='',
            cooperative_runtime_capture=True,process_limits=dict(memory_bytes=6*GIB,maximum_processes=16),
            worker_lock=str(CASE/'native-worker.lock'),artifact_directories={})
        need(supported_specification(specification),'schema_7')
        support.save(CASE/'specification.json',specification)
        gate_dir=CASE/'native-gate'
        need(not any(k.startswith('GTEST_') or k=='TIMELEARNER_TEST_MODEL_TIME_US' for k in os.environ),
             'no_inherited_test_controls')
        v['gate_invoked']=True
        gate=run_native_gate(CASE/'specification.json',gate_dir,monitor=monitor,cancel_file=guard.cancel)
        v['gate']=gate
        proc=gate_dir/'process'
        closed=support.read(proc/'result.json')
        v['process']=support.ref(proc/'result.json')
        v['resource_report']=guard.report()
        need(closed['all_processes_closed'] and not closed['descendants_terminated'] and
             closed['cooperative_capture']=='completed' and closed['validity']==gate['validity']=='valid' and
             guard.first_stop is None,'closed_capture')
        inventory=audit_junit(gate_dir/'native.xml',ids,full_names=True)
        need(inventory==gate['inventory'] and inventory['observed']==24,'each_test_exactly_once')
        v['junit']=support.ref(gate_dir/'native.xml')
        v['loaded']=support.ref(proc/'loaded-files.json')
        loaded=support.read(proc/'loaded-files.json')
        system=Path(os.environ['SystemRoot'])/'System32'
        actual=set()
        for row in loaded:
            path=Path(row['path']).resolve(strict=True)
            need(file_record(path)==row,'stable_loaded_file')
            if path.is_relative_to(system):continue
            need(path in pinned and pinned[path]==row,'unexpected_module_'+str(path))
            actual.add(path.name)
        v['runtime_modules']=sorted(actual)
        need({EXE.name,'Qt5Core.dll','gtest.dll'}<=actual,'observed_executable_qt_gtest')
        verify_runtime(manifest)
        need({p:file_record(p) for p in RUN.iterdir()}==pinned and source_closure(SDK)==before and
             snapshot()==build['after'] and support.ref(EXE)==build['executable'],'immutable_after_execution')
        ctx.declaration()
        v.update(complete=True,assertions_passed=gate['assertion_status']=='passed')
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
