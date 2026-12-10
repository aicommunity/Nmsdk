"""Admit corrected481; execute five unique historical request packets once.

Engineering mapping only: no neuronal model, compiler, Train, Cal or P7.
Closed Native outputs are sealed before a separate independent source reader.
"""
import ast
from contextlib import ExitStack,redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace
import uuid
import xml.etree.ElementTree as ET

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE=C.parent/'nmsdk-axone-timelearner'
OWN=C/'p8-native484-source-01'
OLD=C/'decoder-native444-source-01'
BUILD=D/'Reviews/p8-historical481-build-01'
BUILD_SOURCE=C/'p8-codegen481-source-01'
ARTIFACT=D/'Reviews/p8-historical484-artifact-01'
OWNER=C/'p8-native484-owner-01'
GIT=Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
GIB,MIB=1024**3,1024**2
SPANS=(25,50,100,200,480)
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneArborHistoricalRequestMatrix.cpp'
ID='AxoneArborHistoricalRequestMatrix.DecodesEveryPublishedRequestWithoutCreatingModels'
OUT=ARTIFACT
LIFECYCLE=('natural','bound','progress','copy_new','persist_claim','guard','host_slot')


def need(value,reason):
    if not value:raise ValueError('P8_native484_'+reason)


def record(path):
    path=Path(path);before=path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path,*path.parents)),'regular_file')
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for raw in iter(lambda:stream.read(MIB),b''):digest.update(raw)
    after=path.stat();need((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns),'input_changed')
    return dict(bytes=before.st_size,sha256=digest.hexdigest())


def read(path,maximum=MIB):
    need(0<Path(path).stat().st_size<=maximum,'bounded_metadata');return json.loads(Path(path).read_bytes())


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB,'metadata_budget')
    with Path(path).open('xb') as stream:stream.write(raw)


def git(repo,commit,name):
    done=subprocess.run([str(GIT),'-C',str(repo),'show',commit+':'+name],capture_output=True,timeout=60,creationflags=0x08000000)
    need(done.returncode==0 and 0<len(done.stdout)<=MIB,'published_source');return done.stdout


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def exact_functions(path,names):
    tree=ast.parse(path.read_bytes());bodies=[]
    for name in names:
        rows=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
        need(len(rows)==1,'one_qualified_function');bodies.append(rows[0])
    exec(compile(ast.Module(body=bodies,type_ignores=[]),str(path),'exec'),globals())


def initialize():
    need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_historical_native484_source' and len(own['files'])==2,'source_schema')
    need({r['name'] for r in own['files']}=={Path(__file__).name,'p8_historical_native_request_reader.py'},'source_roster')
    for row in own['files']:
        need(record(OWN/row['name'])=={k:row[k] for k in ('bytes','sha256')} and
            (OWN/row['name']).read_bytes()==git(CACHE,own['root_commit'],row['workspace_path']),'source_bytes')
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(GIT),'-C',str(CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==git(CACHE/'Bin',own['bin_commit'],own['policy_workspace_path']) and
        p['kind']=='axone_P8_historical_native_matrix484_protocol' and p['schema_version']==1 and
        p['spans_ms']==list(SPANS) and p['panels']==400 and p['phase_requests']==1920 and p['expected_test_ids']==[ID] and
        all(p[k] is False for k in ('compiler_allowed','models_allowed','full_P8_accepted','automatic_native_retry_allowed','P7_results_required')) and
        p['runtime_execution_allowed'] is True and p['native_limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=300) and
        p['primary_limits']==dict(maximum_primary_bytes=128*MIB,maximum_log_bytes=16*MIB,minimum_free_bytes=64*GIB,guard_poll_seconds=1.) and
        p['reserved_bytes']==p['maximum_archive_bytes']==256*MIB and p['maximum_archive_files']==50000 and
        p['minimum_available_memory_bytes']==12*GIB and p['maximum_host_wait_seconds']==7200,'published_full_scope')
    for row in p['helpers']:
        path=Path(row['path']);need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==git(CACHE,row['root_commit'],row['workspace_path']),'qualified_helper_bytes')
    sys.path[:0]=[str(OLD),str(SDK),str(OWN)]
    global archive_sealer,check_windows_backend,OwnedWorker,DiskCapacity,OutputBudgetGuard,exclusive_dispatch,memory
    global run_native_gate,supported_specification,_filter_argument,verify_runtime,file_record,source_closure
    global build_flags,digest_json,runtime_content_identity
    import archive_sealer
    from runtime_backend_binding import check_windows_backend
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
    from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
    from Scripts.StructTrain.AxoneTimeLearner.run_main_evaluation_pipeline import exclusive_dispatch
    from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
    from Scripts.StructTrain.TimeLearner.native_gate import run_native_gate,supported_specification,_filter_argument
    from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
    from Scripts.StructTrain.TimeLearner.runtime import build_flags,digest_json,file_record,runtime_content_identity,source_closure
    exact_functions(OLD/'qualified_native_lifecycle417.py',LIFECYCLE)
    for name in ('p8_common_input_panels','p8_independent_evaluation'):
        load(name,C/'evaluation-request443-source-01'/(name+'.py'))
    archive_sealer.root_identity(D,p['archive_id'])
    return own,p


def location(span):
    global OUT,ATTEMPT,CASE,CLAIM
    need(type(span) is int and span in SPANS,'known_span')
    ATTEMPT='p8-historical-input-span'+str(span)+'-native-01';CASE='historical_request_span'+str(span)
    OUT=D/'NativeChecks'/ATTEMPT
    CLAIM=C/'p8-historical-input-first-claims-v1'/('span'+str(span))/'claim.json'
    return OUT


def prepared(p):
    proof=bound(p['prepared479_proof']);value=bound(p['prepared479_manifest'])
    need(proof['complete'] is True and proof['panels']==value['panels']==400 and
        proof['phase_requests']==value['phase_requests']==1920 and proof['manifest']==p['prepared479_manifest'] and
        proof['source_inputs_unchanged'] is True and value['actual_model_freeze_attested'] is value['scientific_P8_admitted'] is False,
        'accepted_all400_input_packets')
    rows=value['packets'];need([r['span_ms'] for r in rows]==list(SPANS) and len(rows)==5,'all5_packets')
    for row in rows:
        need(row['panels']==80 and row['requests']==384 and record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'exact_whole_span_packet')
    return {r['span_ms']:r for r in rows}


def artifact(own,p):
    global OUT
    OUT=ARTIFACT;OUT.mkdir(exist_ok=False)
    state=dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_executed=False,full_P8_accepted=False)
    try:
        before=source_closure(SDK);owner=bound(p['build_owner']);proof=bound(p['build_proof']);source=bound(p['build_descriptor'])
        job=C/'p8-historical481-job-01';closed,identity,request=[read(job/name) for name in ('result.json','owned-process.json','request.json')]
        need(natural(owner) and owner==closed and identity['pid']==3424 and identity['creation_filetime']==
            closed['process_times']['creation_filetime']=='134413608404124738' and
            identity['job_name']==request['job_name']==closed['job_name']=='Local\\AxoneWorker-7ea26b44-6ac8-4d27-b6a8-4a458d5ff023','actual_closed481')
        need(proof['complete'] is proof['finished'] is True and proof['producer_root']==source['root_commit']==p['compiled_root_commit'] and
            proof['producer_bin']==source['bin_commit']==p['compiled_bin_commit'] and proof['compiled_units']==1 and proof['carried442_objects']==94 and
            proof['source_files']==644 and proof['linked_required_tests']==1 and proof['compiler_executed'] is proof['new_executable_linked'] is True and
            proof['models_executed'] is proof['test_bodies_executed'] is proof['old_objects_recompiled'] is False,'complete_single_TU_codegen')
        original=read(BUILD_SOURCE/'protocol.json')
        need((BUILD_SOURCE/'protocol.json').read_bytes()==git(CACHE/'Bin',source['bin_commit'],source['policy_workspace_path']),'compiled_policy')
        for row in source['files']:
            need(record(BUILD_SOURCE/row['name'])=={k:row[k] for k in ('bytes','sha256')} and
                (BUILD_SOURCE/row['name']).read_bytes()==git(CACHE,source['root_commit'],row['workspace_path']),'compiled_source_package')
        need(before['root']['head']==original['compiled_base_root'] and
            all(before[k]['head']==v for k,v in original['compiled_submodule_heads'].items()),'same_compiled_base_sdk')
        plan=read(BUILD/'build-plan.json');need(len(plan['object_inputs'])==95 and len(plan['carried_object_records'])==94 and
            plan['old_objects_recompiled'] is plan['models_allowed'] is False,'all95_link_objects')
        protected={}
        for path,ref in plan['carried_object_records'].items():need(record(path)==ref,'all94_carried_objects');protected[path]=ref
        item=read(BUILD/'native-object.json');need(item==proof['compiled_object'] and item['compile_result']==read(BUILD/'compile-native-result.json') and
            item['compile_result']['returncode']==0 and item['source']==dict(path=str(BUILD/'source'/TEST),**record(BUILD/'source'/TEST)) and
            record(item['object']['path'])=={k:item['object'][k] for k in ('bytes','sha256')},'actual_corrected_object')
        need((BUILD/'compile-native.rsp').read_text(encoding='utf-8').replace('\r\n','\n')==subprocess.list2cmdline(plan['compile_arguments']['native'][1:])+'\n' and
            record(BUILD/'compile-native.rsp')==item['compile_result']['response'],'actual_compile_response')
        protected[item['object']['path']]=record(item['object']['path'])
        sources=read(BUILD/'materialized-source.json');need(len(sources)==644,'complete644_sources')
        load('native_test_extension',C/'evaluation-decoder442-source-01/native_test_extension.py')
        native_helper=load('P8_native484_compile_helper',C/'evaluation-decoder442-source-01/qualified_compile394.py');native_helper.OUT=OUT
        roots={'root':(CACHE,'297733cd6c6096d13de587126f00c08f66d99398'),
            'pulse':(CACHE/'Libraries/Nmsdk-PulseLib','e9d93b800014f5de3201ed1738d5c33a896848c8'),
            'bin':(CACHE/'Bin','ca7760f01e8b71975e89c7cfc5a6f8edfe826ca2'),
            'new':(CACHE,source['root_commit'])}
        with ExitStack() as stack:
            readers={key:stack.enter_context(native_helper.Blobs(repo,key)) for key,(repo,commit) in roots.items()}
            for name,ref in sources.items():
                path=BUILD/'source'/name;need(record(path)==ref,'materialized_source_bytes')
                if name==TEST:key,relative='new',name
                elif name.startswith('Libraries/Nmsdk-PulseLib/'):key,relative='pulse',name[len('Libraries/Nmsdk-PulseLib/'):]
                elif name.startswith('Bin/'):key,relative='bin',name[4:]
                else:key,relative='root',name
                need(path.read_bytes()==readers[key].get(roots[key][1],relative),'materialized_git_blob');protected[str(path)]=ref
        headers=read(BUILD/'consumed-header-inputs.json')
        need(0<len(headers)<=4096 and all(record(path)==ref for path,ref in headers.items()),'actual_consumed_headers')
        protected.update(headers)
        for path,ref in bound(original['carried394_inputs'])['dependencies'].items():need(record(path)==ref,'base_link_libraries');protected[path]=ref
        exe=BUILD/'runtime/Test_PulseLib_StorageComponents.exe'
        need(proof['executable']==read(BUILD/'linked-executable.json')['executable']==dict(path=str(exe),**record(exe)) and
            read(BUILD/'link-result.json')['returncode']==read(BUILD/'linked-tests-result.json')['returncode']==0 and
            read(BUILD/'linked-inventory.json')==dict(test_ids=[ID],test_bodies_executed=False,scientific_P8_accepted=False),'exact_link_and_listing')
        parent=D/'Reviews/evaluation-decoder442-build-01/runtime';runtime=BUILD/'runtime'
        assets={path.relative_to(parent).as_posix():record(path) for path in parent.rglob('*') if path.is_file() and path.suffix.lower()=='.dll'}
        need(1<=len(assets)<=128 and any(Path(n).name.lower()=='qt5core.dll' for n in assets),'actual_dll_roster')
        assets.update({n:record(parent/n) for n in ('NeuroModelerConsole.ini','qt.conf')})
        need({q.relative_to(runtime).as_posix() for q in runtime.rglob('*') if q.is_file()}==set(assets)|{exe.name},'runtime_namespace')
        for name,ref in assets.items():need(record(runtime/name)==ref,'same_actual_asset');protected[str(runtime/name)]=ref
        protected[str(exe)]=record(exe)
        compiler=Path(original['compiler']);need(record(compiler)==original['compiler_record'],'same_compiler')
        templates=read(BUILD/'compiler-templates.json')
        need(templates['commands']==bound(original['carried394_templates'])['commands'] and
            record(Path(original['build'])/'CMakeCache.txt')==templates['cache_record'],'same_build_cache_and_templates')
        protected[str(compiler)]=record(compiler)
        protected[str(Path(original['build'])/'CMakeCache.txt')]=templates['cache_record']
        backend=file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py')
        flags=build_flags(Path(original['build'])/'CMakeCache.txt')
        flags.update(role='axon_historical_request_decoder_scoped_extension',compiled_test_root=source['root_commit'],compiled_test_bin=source['bin_commit'],
            compiled_library_basis_root=proof['compiled_basis_root'],compiled_library_basis_pulse=proof['compiled_basis_pulse'],
            full_current_sdk_rebuilt='false',carried442_object_count='94',new_codegen_units='1',
            closed_build_owner_sha256=p['build_owner']['sha256'],closed_build_proof_sha256=p['build_proof']['sha256'],
            materialized_source_index_sha256=record(BUILD/'materialized-source.json')['sha256'],
            consumed_header_index_sha256=record(BUILD/'consumed-header-inputs.json')['sha256'],windows_backend_sha256=backend['sha256'],
            qt_conf_sha256=assets['qt.conf']['sha256'],admission_controller_sha256=record(__file__)['sha256'])
        manifest=dict(schema_version=2,source_closure=before,windows_source_root=str(SDK),executable=file_record(exe),
            app_ini=file_record(runtime/'NeuroModelerConsole.ini'),compiler=file_record(compiler),build_flags=flags,
            resolved_libraries=[file_record(runtime/n) for n in sorted(assets) if n.lower().endswith('.dll')],loaded_process_files=None,
            windows_backend=backend,runtime_auxiliary_files={'qt.conf':file_record(runtime/'qt.conf')},
            loader_environment=dict(PATH=str(runtime)+';'+str(GIT.parent)+r';C:\Windows\System32',QT_PLUGIN_PATH=None,QT_QPA_PLATFORM='offscreen'))
        manifest['runtime_identity']=runtime_content_identity(manifest);manifest['runtime_fingerprint']=digest_json(manifest['runtime_identity'])
        verify_runtime(manifest);check_windows_backend(manifest,backend);prepared(p)
        need(source_closure(SDK)==before and all(record(path)==ref for path,ref in protected.items()),'unchanged_artifact_inputs')
        save(OUT/'runtime.json',manifest);save(OUT/'protected-inputs.json',protected)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],materialized_git_blobs=644,
            consumed_headers=len(headers),carried_objects=94,compiled_units=1,runtime_fingerprint=manifest['runtime_fingerprint'],
            runtime_manifest=dict(path=str(OUT/'runtime.json'),**record(OUT/'runtime.json')),
            protected_inputs=dict(path=str(OUT/'protected-inputs.json'),**record(OUT/'protected-inputs.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def artifact_ready():
    proof=read(ARTIFACT/'verification.json');owner=read(ARTIFACT/'owner.json')
    need(natural(owner) and proof['complete'] is proof['finished'] is True,'closed_artifact_admission')
    manifest=bound(proof['runtime_manifest']);need(manifest['runtime_fingerprint']==proof['runtime_fingerprint'],'same_admitted_runtime')
    protected=bound(proof['protected_inputs']);need(all(record(path)==ref for path,ref in protected.items()),'protected_artifact_inputs')
    verify_runtime(manifest);check_windows_backend(manifest,file_record(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py'))
    need(source_closure(SDK)==manifest['source_closure'],'unchanged_sdk')
    return manifest


def case_worker(own,p,span):
    location(span);OUT.mkdir(exist_ok=False)
    state=dict(kind='axone_server15_native_gate',schema_version=1,execution_scope='historical_request_mapping',
        expected_cases=1,selected_test_id=ID,execution_node='AQUA3060',complete=False,finished=False,native_checks_passed=False,
        models_executed=False,compiler_executed=False,physical_model_windows=0,actual_model_freeze_attested=False,
        full_P8_accepted=False,native_launch_consumed=False,quantity_settled=False,training_requested=False,
        calibration_requested=False,classification_requested=False,scientific_verdict=None)
    slot=monitor=None
    try:
        manifest=artifact_ready();packet=prepared(p)[span]
        specification=dict(kind='timelearner_native_test_gate',schema_version=8,runtime_manifest=str(ARTIFACT/'runtime.json'),source_root=str(SDK),
            expected_test_ids=[ID],maximum_wall_seconds=300,asan_options='',cooperative_runtime_capture=True,
            process_limits=dict(memory_bytes=2*GIB,maximum_processes=16),worker_lock=str(D/'Locks/native-worker.lock'),artifact_directories={},
            data_inputs=[dict(name='P8_request_matrix',path=packet['path'],bytes=packet['bytes'],sha256=packet['sha256'])])
        need(supported_specification(specification),'supported_schema8_and_data');_filter_argument(specification)
        save(OUT/'gate-specification.json',specification);save(OUT/'source-protocol.json',p)
        need(not CLAIM.parent.exists(),'primary_request_span_already_claimed_no_retry')
        pool=DiskCapacity(p['capacity_registry']);need(pool.capability['storage_id']==p['archive_id'] and pool.capability['volume_serial']==p['volume_serial'] and
            Path(pool.capability['disk_root']).resolve()==D,'same_data_capacity')
        slot=host_slot(p,time.monotonic()+p['maximum_host_wait_seconds']);artifact_ready()
        monitor=guard(p);save(OUT/'resource-preflight.json',monitor.preflight())
        ticket=pool.reserve(ATTEMPT,CASE,p['compiled_base_root'],p['reserved_bytes'],uuid.uuid4().hex)
        state['capacity_ticket']=dict(path=str(ticket),**record(ticket))
        admitted=pool.admit(ticket,case_id=CASE,root_commit=p['compiled_base_root'],storage_id=p['archive_id'],minimum_bytes=p['reserved_bytes'])
        claim=dict(kind='axone_P8_historical_request_first_native_claim',schema_version=1,span_ms=span,panels=80,phase_requests=384,
            packet=packet,compiled_test_source=record(BUILD/'source'/TEST),attempt_id=ATTEMPT,producer_root=own['root_commit'],
            runtime_fingerprint=manifest['runtime_fingerprint'],capacity_admission=admitted,automatic_native_retry_allowed=False,
            models_allowed=False,actual_model_freeze_attested=False)
        CLAIM.parent.mkdir(parents=True,exist_ok=False);persist_claim(claim);copy_new(CLAIM,OUT/'first-native-claim.json')
        state.update(native_launch_consumed=True,first_claim_record=record(CLAIM),input_packet=packet)
        gate=run_native_gate(OUT/'gate-specification.json',OUT/'native-gate',monitor=monitor,cancel_file=monitor.cancel)
        process=read(OUT/'native-gate/process/result.json');state.update(gate=gate,native_process=process)
        need(process['all_processes_closed'] and gate['validity']=='valid' and gate['assertion_status'] in ('passed','failed'),'actual_native_closure')
        artifact_ready();need(record(CLAIM)==record(OUT/'first-native-claim.json'),'unchanged_claim')
        state.update(complete=True,native_checks_passed=gate['assertion_status']=='passed',span_ms=span,
            decoded_output_exists=(OUT/'native-gate/native/p8-request-decoded.jsonl').is_file(),source_runtime_unchanged=True)
    except Exception:state['error']=traceback.format_exc()
    finally:
        if slot is not None:
            try:slot.__exit__(None,None,None)
            except Exception:state.update(complete=False,slot_release_error=traceback.format_exc())
        if monitor is not None:
            try:state['resource_report']=monitor.report()
            except Exception:state.update(complete=False,resource_report_error=traceback.format_exc())
        state['finished']=True;save(OUT/'result.json',state)
    return 0 if state['complete'] else 1


def seal_worker(p,span):
    location(span);job=read(OWNER/('span'+str(span)+'-native-job.json'));need(job['all_processes_closed'],'actual_case_worker_closed')
    save(OUT/'whole-worker-job.json',job)
    copy_new(OWN/'source.json',OUT/'execution-source.json');copy_new(OWN/'protocol.json',OUT/'execution-protocol.json')
    for row in read(OWN/'source.json')['files']:copy_new(OWN/row['name'],OUT/('execution-'+row['name']))
    pointer=D/'Seals'/ATTEMPT/'pointer.archive.json'
    args=dict(data_root=D,archive_id=p['archive_id'],maximum_bytes=p['maximum_archive_bytes'],maximum_files=p['maximum_archive_files'])
    with redirect_stdout(io.StringIO()):
        archive_sealer.seal(SimpleNamespace(**args,attempt=OUT,role='native',seal_id=ATTEMPT))
        archive_sealer.verify(SimpleNamespace(**args,verify_pointer=pointer))
    save(Path.cwd()/'verification.json',dict(complete=True,pointer=dict(path=str(pointer),**record(pointer)),models_executed=False))
    return 0


def reader_worker(p,span):
    location(span);case=read(OWNER/('span'+str(span)+'-case.json'))
    need(case['complete'] is True and case['native_checks_passed'] is True and natural(case['owned_job']) and
        natural(case['seal_job']) and case['quantity_settled'] is True,'closed_actual_native_and_seal_required')
    pointer=bound(case['pointer']);need(pointer['attempt_relative']=='NativeChecks/'+ATTEMPT,'same_retained_native')
    with redirect_stdout(io.StringIO()):archive_sealer.verify(SimpleNamespace(data_root=D,archive_id=p['archive_id'],
        maximum_bytes=p['maximum_archive_bytes'],maximum_files=p['maximum_archive_files'],verify_pointer=Path(case['pointer']['path'])))
    need(read(OUT/'whole-worker-job.json')==case['owned_job'],'sealed_actual_worker_job')
    actual=read(OUT/'native-gate/process/result.json');need(actual['all_processes_closed'] and actual['returncode']==0,'native_process_closed')
    xml=list(ET.parse(OUT/'native-gate/native.xml').iter('testcase'))
    need(len(xml)==1 and xml[0].get('classname')+'.'+xml[0].get('name')==ID and not list(xml[0].iter('failure')) and not list(xml[0].iter('skipped')),'actual_test_xml')
    reader=load('P8_native484_independent_reader',OWN/'p8_historical_native_request_reader.py')
    source_loader=source_provider(p,span)
    packet=prepared(p)[span]
    result=reader.verify_span(packet['path'],OUT/'native-gate/native/p8-request-decoded.jsonl',source_loader)
    save(Path.cwd()/'verification.json',dict(complete=True,span_reading=result,models_executed=False,scientific_P8_admitted=False))
    return 0


def source_provider(p,span):
    inventory=bound(p['source443_inventory']);scope=D/'Reviews/evaluation-request443-01/inputs/Bin'
    def raw(name):
        need(name in inventory and record(scope/name)==inventory[name],'actual_source_loader');return (scope/name).read_bytes()
    def source_loader(panel_id):
        span_name='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
        return dict(panel=raw(span_name+'P8/common-input-panels-v1/'+panel_id+'.json'),
            evaluation=raw(span_name+'P8/independent-evaluation-source-v1/'+panel_id.replace('p8_inputs_','p8_eval_')+'.json'),
            corpus=raw(span_name+'P6/main-inputs-v1/span'+str(span)+'_f20000.json'))
    return source_loader


def fault_worker(p):
    location(25);case=read(OWNER/'span25-case.json')
    need(case['complete'] and case['native_checks_passed'] and natural(case['owned_job']) and natural(case['seal_job']),
        'actual_native_required_for_fault_controls')
    original=OUT/'native-gate/native/p8-request-decoded.jsonl';before=record(original);packet=prepared(p)[25]
    reader=load('P8_native484_fault_reader',OWN/'p8_historical_native_request_reader.py');load_source=source_provider(p,25)
    controls=[]
    for mode in ('isi_bit','source_tick','receiver_target','primary_projection','cold_ordinal','missing_completion'):
        target=Path.cwd()/('mutated-'+mode+'.jsonl');changed=False
        with original.open('rb') as src,target.open('xb') as dst:
            for raw in src:
                need(len(raw)<=MIB,'fault_fixture_line_budget');row=json.loads(raw)
                if mode=='missing_completion' and row.get('kind')=='axone_P8_historical_native_decoded_completion':changed=True;continue
                if not changed and row.get('kind')=='axone_P8_historical_native_decoded_row':
                    decoded=row['decoded']
                    if mode=='isi_bit':
                        value=decoded['trials'][0]['isi_bits'][0];decoded['trials'][0]['isi_bits'][0]=value[:-1]+('0' if value[-1]!='0' else '1');changed=True
                    elif mode=='source_tick':decoded['trials'][0]['source_ticks'][0]+=1;changed=True
                    elif mode=='receiver_target':decoded['recipients'][0]['target_sample_id']='undeclared_target';changed=True
                    elif mode=='primary_projection':decoded['primary_projections'][0].pop();changed=True
                    elif mode=='cold_ordinal' and decoded['phase']=='ColdTargetReplay':decoded['first_ordinal']+=1;changed=True
                dst.write((json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())
        need(changed,'actual_fault_applied')
        try:reader.verify_span(packet['path'],target,load_source)
        except ValueError as error:
            need(str(error).startswith('P8_historical_native_read_'),'expected_reader_rejection')
            controls.append(dict(control=mode,rejected=True,reason=str(error),mutated_copy=dict(path=str(target),**record(target))))
        else:raise ValueError('P8_native484_mutated_native_output_was_accepted')
        need(record(original)==before,'retained_actual_native_changed')
    save(Path.cwd()/'verification.json',dict(complete=True,controls=controls,controls_run=6,actual_native_output_unchanged=True,
        model_or_native_replayed=False,models_executed=False,scientific_P8_admitted=False))
    return 0


def main():
    own,p=initialize()
    if len(sys.argv)==2 and sys.argv[1]=='--artifact':return artifact(own,p)
    if len(sys.argv)==2 and sys.argv[1]=='--fault-controls':return fault_worker(p)
    if len(sys.argv)==3:
        span=int(sys.argv[2])
        if sys.argv[1]=='--case-worker':return case_worker(own,p,span)
        if sys.argv[1]=='--seal':return seal_worker(p,span)
        if sys.argv[1]=='--reader':return reader_worker(p,span)
    need(not sys.argv[1:],'explicit_first_native_matrix');OWNER.mkdir(exist_ok=False)
    state=dict(complete=False,finished=False,cases={},models_executed=False,full_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--artifact'],output=C/'p8-native484-artifact-job-01',
            memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=3600) as job:closed=job.wait()
        save(ARTIFACT/'owner.json',closed);state['artifact_owner']=closed;need(natural(closed),'closed_artifact_required')
        pool=DiskCapacity(p['capacity_registry'])
        with pool.transaction() as db:amounts=pool.quantities(db)
        need(amounts['capacity_bytes']-amounts['reserved_bytes']-amounts['committed_bytes']>=5*p['reserved_bytes'],'whole5_quantity_budget')
        readings=[]
        for span in SPANS:
            row=dict(complete=False,native_checks_passed=False,quantity_settled=False);state['cases'][str(span)]=row
            with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--case-worker',str(span)],output=C/('p8-native484-span'+str(span)+'-job-01'),
                memory_bytes=4*GIB,maximum_processes=32,maximum_wall_seconds=8400) as job:closed=job.wait()
            row['owned_job']=closed;save(OWNER/('span'+str(span)+'-native-job.json'),closed);location(span)
            result=read(OUT/'result.json');row['native_checks_passed']=result['native_checks_passed']
            need(closed['all_processes_closed'],'own_case_job_still_open')
            seal_output=C/('p8-native484-span'+str(span)+'-seal-01')
            with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--seal',str(span)],output=seal_output,
                memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:sealed=job.wait()
            row['seal_job']=sealed;need(natural(sealed),'case_seal_failed_native_preserved')
            seal=read(seal_output/'verification.json');row['pointer']=seal['pointer']
            ticket=bound(result['capacity_ticket']);pointer=bound(seal['pointer'])
            settled=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
            row.update(quantity_settled=True,capacity_settlement=settled,complete=natural(closed) and result['complete'] and row['native_checks_passed'])
            save(OWNER/('span'+str(span)+'-case.json'),row);save(OWNER/('matrix-after-span'+str(span)+'.json'),state)
            need(row['complete'],'native_failed_no_automatic_replay')
            reading=C/('p8-native484-span'+str(span)+'-reading-01')
            with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--reader',str(span)],output=reading,
                memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:read_closed=job.wait()
            row['reader_owner']=read_closed;need(natural(read_closed),'reader_failed_native_retained')
            proof=read(reading/'verification.json');need(proof['complete'],'incomplete_independent_reading')
            readings.append(proof['span_reading'])
        reader=load('P8_native484_matrix_reader',OWN/'p8_historical_native_request_reader.py')
        state['engineering_mapping_readback']=reader.complete_matrix(readings)
        faults=C/'p8-native484-fault-controls-01'
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--fault-controls'],output=faults,
            memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:fault_closed=job.wait()
        state['reader_fault_control_owner']=fault_closed;need(natural(fault_closed),'reader_fault_control_job')
        fault=read(faults/'verification.json');need(fault['complete'] and fault['controls_run']==6,'all6_actual_output_fault_controls')
        state.update(complete=True,reader_qualification_complete=True,reader_fault_controls= dict(path=str(faults/'verification.json'),**record(faults/'verification.json')),
            scientific_P8_admitted=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
