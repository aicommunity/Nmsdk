"""Independent audit of exact755 source, headers,97 objects and unchanged DLLs."""
from contextlib import ExitStack
import importlib.util
import json
import shutil
from pathlib import Path
import subprocess
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer756-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('audit756_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_detached_leaf756_runtime_audit' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['scientific_runtime_admitted'] is False and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800),'finite756_metadata_only')
ctx=support.PeerControl(756,Path(__file__),P,source_files=9)
BUILD=D/'Reviews/p8-detached-leaf755-build-01';OLD=D/'Reviews/p8-dependency664-runtime-admission-01'
OUT=D/'Reviews/p8-detached-leaf756-runtime-admission-01';SOURCE=D/'Reviews/p8-attachment661-build-01'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8LeafReplay.cpp'
HEADERS=['Tests/Integration/Support/AxoneP8ScientificModel.h','Tests/Integration/Support/AxoneP8ScientificFiles.h']
ID='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf'
MIB=1024**2
need,read,record,load=support.need,support.read,support.record,support.load


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=8*MIB and Path(path).parent==OUT,'own756_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw)


def audit(own):
    directory=C/'p8-peer755-aqua3060-01';receipt='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed755/'
    for name in ('verification.json','owner.json'):
        need((directory/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],receipt+name),'exact_closed755_'+name)
    proof=read(directory/'verification.json');owner=read(directory/'owner.json')
    identity=read(directory/'owned-job/owned-process.json')
    need(owner==read(directory/'owned-job/result.json') and support.natural(owner) and
        owner['process_times']['creation_filetime']==identity['creation_filetime'] and owner['job_name']==identity['job_name'] and
        proof==read(BUILD/'verification.json') and proof['complete'] is True and proof['finished'] is True and
        proof['compiler_executed'] is proof['successful_new_OBJ_saved'] is proof['new_executable_linked'] is True and
        proof['Native_bodies_executed'] is False and proof['test_id']==ID and proof['new_TU']==TEST,
        'positive_closed755_without_scientific_bodies')
    actual=C/'p8-peer755-source-01/compile-detached-leaf755.py'
    need(actual.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer755/compile-detached-leaf755.py'),'exact755_build_controller')
    build_source=read(actual.parent/'source.json')
    need(build_source['root_commit']=='d9fef1707e19f8fab3fb82259882d7b508fdad51' and
        build_source['bin_commit']=='d43593ef6d07e0f8b6eeec854b92078ef912e002' and len(build_source['files'])==11,'build_source_identity')
    need((actual.parent/'source.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],receipt+'source/source.json'),
        'exact755_source_descriptor')
    for row in build_source['files']:
        need(record(actual.parent/row['name'])=={k:row[k] for k in ('bytes','sha256')},'all755_declared_source_bytes')
    for name in ('build-plan.json','compile-conduction.rsp','conduction-compile-result.json','conduction-object.json',
        'conduction-dependencies.json','conduction-consumed-headers.json','consumed-header-inputs.json','materialized-source.json',
        'retained-source-inputs.json','link-inputs.rsp','link-result.json','linked-executable.json','linked-inventory.json',
        'linked-tests-result.json'):
        need((BUILD/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],receipt+'build/'+name),
            'exact_preserved_original734_'+name)
    previous=C/'p8-codegen507-source-01/compile-cal-continuation507.py'
    need(previous.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-codegen507/compile-cal-continuation507.py'),'same507_basis')
    _,_,old,retained,prior,p,base=load('audit756_507',previous).initialize()
    sys.path[:0]=[str(prior.OLD),str(SDK),str(C/'decoder-native444-source-01')]
    from runtime_backend_binding import check_windows_backend
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import digest_json,file_record,runtime_content_identity,source_closure
    helper=load('audit756_394',prior.OLD/'qualified_compile394.py');helper.OUT=OUT
    before=source_closure(SDK);oldproof=read(OLD/'verification.json');oldref=oldproof['protected_inputs']
    need(record(oldref['path'])=={k:oldref[k] for k in ('bytes','sha256')},'qualified664_protected_index')
    protected=read(oldref['path'],8*MIB)
    need(all(record(path)==row for path,row in protected.items()),'all664_original_inputs_unchanged')
    scope=BUILD/'source';sources=read(BUILD/'materialized-source.json');oldindex=read(SOURCE/'materialized-source.json')
    need(len(sources)==648 and set(sources)==set(oldindex)|{TEST},'all648_sources')
    for name,row in sources.items():
        rel=Path(name);need(not rel.is_absolute() and '..' not in rel.parts,'source_relative')
        target=scope/rel;need(record(target)==row,'actual_source_bytes')
        if name==TEST or name in HEADERS:
            need(target.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],name),'current_git_source')
        else:need(row==oldindex[name] and row==protected[str(SOURCE/'source'/rel)],'independently_accepted661_source')
        protected[str(target)]=row
    plan=read(BUILD/'build-plan.json');priorplan=read(D/'Reviews/p8-native-rewire663-link-01/build-plan.json')
    objects=plan['object_inputs'];need(len(objects)==len(set(objects))==97 and objects[:96]==priorplan['object_inputs'] and
        objects[-1]==str(BUILD/'conduction.obj') and plan['new_codegen_units']==1 and plan['retained_fixed661_units']==2,'exact97_objects')
    need(plan['carried_object_records']=={path:protected[path] for path in objects[:96]},'all96_accepted_objects')
    obj=read(BUILD/'conduction-object.json');need(obj['compile_result']==read(BUILD/'conduction-compile-result.json') and
        obj['object']==support.ref(objects[-1]) and
        obj['source']==support.ref(scope/TEST) and obj['compiler']==p['compiler_record'] and obj['compile_result']['returncode']==0,'actual_control_codegen')
    compiler=Path(p['compiler']);selected,wanted=helper.templates(Path(p['build']),compiler)
    helper.OUT=BUILD
    expected=helper.compile_arguments(selected['native'],wanted['native'],scope/TEST,scope,Path(objects[-1]),'native',p)
    expected=[str(BUILD/'conduction-dependencies.json') if v==str(BUILD/'native-dependencies.json') else v for v in expected]
    need(plan['compile_arguments']=={'conduction':expected},'reconstructed_control_compile_command')
    response=BUILD/'compile-conduction.rsp'
    need(record(response)==obj['compile_result']['response'] and response.read_text(encoding='utf-8').replace('\r\n','\n')==subprocess.list2cmdline(expected[1:])+'\n','actual_compiler_response')
    deps=read(BUILD/'conduction-dependencies.json',16*MIB);summary=read(BUILD/'conduction-consumed-headers.json');headers=read(BUILD/'consumed-header-inputs.json')
    need(deps['Version'] in ('1.0','1.1','1.2') and record(BUILD/'conduction-dependencies.json')==summary['dependencies_record'],'actual_compiler_dependencies')
    data=deps['Data'];paths={str(Path(path).resolve(strict=True)) for path in data['Includes']}
    need(Path(data['Source']).resolve()==(scope/TEST).resolve() and not data.get('ImportedModules') and not data.get('ImportedHeaderUnits') and
        0<len(paths)<=4096 and paths==set(headers) and len(paths)==summary['header_count'],'all_consumed_headers')
    for h in HEADERS:need(str((scope/h).resolve()) in paths,'control_consumed_fixed_header')
    external=[Path(v).resolve(strict=True) for v in p['external_header_roots']]
    independently={};helper.OUT=OUT
    shutil.copyfile(BUILD/'conduction-dependencies.json',OUT/'conduction-dependencies.json')
    with ExitStack() as stack:
        helper.actual_headers('conduction',scope/TEST,scope,sources,before,external,stack,{},independently)
    need(independently==headers,'independent_header_origin_audit')
    protected.update(headers);protected[str(response)]=record(response);protected[objects[-1]]=record(objects[-1])
    exe=BUILD/'runtime/Test_PulseLib_StorageComponents.exe'
    need(read(BUILD/'linked-executable.json')['executable']==support.ref(exe) and
        read(BUILD/'link-result.json')['returncode']==read(BUILD/'linked-tests-result.json')['returncode']==0 and
        read(BUILD/'linked-inventory.json')==dict(test_ids=[ID],test_bodies_executed=False),'actual_link_inventory')
    rsp=BUILD/'link-inputs.rsp'
    need(rsp.read_text(encoding='utf-8').replace('\r\n','\n')==subprocess.list2cmdline(objects+plan['library_arguments'])+'\n','actual_link_response')
    lifecycle=read(BUILD/'compiler-auxiliary-lifecycle.json')
    need((BUILD/'compiler-auxiliary-lifecycle.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
        receipt+'build/compiler-auxiliary-lifecycle.json') and lifecycle['operation_completed'] is True and
        'operation_error' not in lifecycle and lifecycle['observation']['processes_terminated_by_this_helper'] is False,
        'actual_successful_compiler_completion')
    if lifecycle['controlled_auxiliary_termination']:
        retired=lifecycle['retirement'];actor=retired['identity'];documents=retired['documents']
        need(lifecycle['compiler_or_scientific_process_terminated'] is lifecycle['original_worker_terminated'] is False and
            Path(actor['executable']).resolve()==(compiler.parent/'vctip.exe').resolve() and
            int(actor['creation_filetime'])>=int(identity['creation_filetime']) and
            retired['same_handle_exit_times']['creation_filetime']==actor['creation_filetime'] and
            retired['same_process_handle_used'] is retired['no_worker_children_verified'] is True and
            retired['controlled_exit_code']==9002 and documents['original_Job']==identity['job_name'] and
            documents['no_active_codegen_or_scientific_child'] is True and
            lifecycle['observation']['controlled_idle_vctip_exit_accounted'] is True,'only_declared_owned_idle_auxiliary_retired')
    else:need(lifecycle['observation']['all_nonconsole_auxiliaries_closed_naturally'] is True,'all_auxiliaries_natural')
    manifest=read(OLD/'runtime.json');verify_runtime(manifest)
    manifest['executable']=file_record(exe);runtime=exe.parent
    for field in ('app_ini',):
        oldrow=manifest[field];path=runtime/Path(oldrow['path']).name
        need(record(path)==dict(bytes=oldrow['size'],sha256=oldrow['sha256']),'same_runtime_asset');manifest[field]=file_record(path)
    libraries=[]
    for row in manifest['resolved_libraries']:
        path=runtime/Path(row['path']).name;need(record(path)==dict(bytes=row['size'],sha256=row['sha256']),'same_dll');libraries.append(file_record(path))
    manifest['resolved_libraries']=libraries
    qt=runtime/'qt.conf';oldqt=manifest['runtime_auxiliary_files']['qt.conf'];need(record(qt)==dict(bytes=oldqt['size'],sha256=oldqt['sha256']),'same_qtconf')
    manifest['runtime_auxiliary_files']={'qt.conf':file_record(qt)}
    flags=manifest['build_flags'];flags.update(role='axon_P8_detached_leaf_two_saved_stream_diagnostic',
        control_source_root=build_source['root_commit'],control_source_bin=build_source['bin_commit'],control_new_codegen_units='1',
        retained_fixed661_units='2',retained_objects='96',linked_objects='97',scientific_runtime_admitted='false',
        control_build_proof_sha256=record(BUILD/'verification.json')['sha256'],control_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'],
        original_build_controller_complete='true',independent_artifact_audit='true',
        control_auxiliary_natural_exit=str(not lifecycle['controlled_auxiliary_termination']).lower(),
        control_auxiliary_receipt_sha256=record(BUILD/'compiler-auxiliary-lifecycle.json')['sha256'])
    manifest['loader_environment']['PATH']=str(runtime)+';'+str(support.GIT.parent)+r';C:\Windows\System32'
    manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
    verify_runtime(manifest);check_windows_backend(manifest,manifest['windows_backend'])
    need(source_closure(SDK)==before and all(record(path)==row for path,row in protected.items()),'all_original_inputs_unchanged')
    save(OUT/'runtime.json',manifest);save(OUT/'protected-inputs.json',protected)
    return dict(complete=True,producer_root=own['root_commit'],source_files=648,consumed_headers=len(paths),linked_objects=97,
        new_codegen_units=1,retained_objects=96,retained_fixed661_units=2,Native_executed=False,scientific_runtime_admitted=False,
        original755_complete=True,independent_artifact_audit=True,test_id=ID,
        numerical_equivalence_attested=False,runtime_fingerprint=manifest['runtime_fingerprint'],runtime_manifest=support.ref(OUT/'runtime.json'),
        protected_inputs=support.ref(OUT/'protected-inputs.json'))


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);value.update(audit(own))
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
