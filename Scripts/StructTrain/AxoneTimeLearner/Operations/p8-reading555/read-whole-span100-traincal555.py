"""Wait for existing554 publication; seal/account and independently read551.

No Native, compiler, simulation, new claims/reservations or Train/Cal/Test.
A closed infrastructure negative is archived without claiming scientific data
acceptance. A valid negative scientific Train is read without requiring Exact.
"""
import ast
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-reading555-source-01'
OUT=D/'Reviews/p8-whole-span100-TrainCal555-reading-01'
JOB=C/'p8-reading555-job-01'
PRIMARY=D/'NativeChecks/p8-traincal551-n14-span100-r01-seq-01'
MIB,GIB=1024**2,1024**3
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_reading555_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_reading555_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=8*MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_reading555_source' and len(own['files'])==8,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_whole_span100_TrainCal555_reading',schema_version=1,node='AQUA3060',execution_node='RYZEN7-5825U',
        actual_parent_attempt='p8-traincal551-n14-span100-r01-seq-01',parent_root='07086b5315c278d3fcee551fc2cccd35be76314d',
        publication_root='d49a5c8d4b94df6c4eede7e42fc47f5603f3d1ff',qualified_negative_Train_reader_root='8f9e6a94e5a9f959b95669293882eb3ea5745c0e',
        closed_actor_helper_checks=6,maximum_wait_seconds=118800,maximum_output_bytes=256*MIB,
        maximum_archive_bytes=8*GIB,maximum_archive_files=50000,
        Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
        TrainCalTest_replay_allowed=False,threshold_selection_allowed=False,full_P8_accepted=False,
        limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=129600)),'published_scope')
    sys.path.insert(0,str(SDK));sys.path.insert(0,str(OWN))
    transport=load('p8_peer_closed_transport',OWN/'p8_peer_closed_transport.py')
    contract=load('P8_reading555_archive',OWN/'p8_peer_traincal100_archive.py')
    sealer=load('P8_reading555_sealer',OWN/'Seal-Server15Attempt.py')
    return own,p,transport,contract,sealer


def qualify_helpers(transport,contract):
    pub=D/'Reviews/p8-span50-Train0-prefix544-01/publication544'
    expected=dict(pid=9056,creation_filetime='134414225250242388',job='Local\\AxoneWorker-60f10690-35b8-47ba-a704-28f18a9ec73e')
    limits=dict(memory_bytes=GIB,maximum_processes=16,maximum_wall_seconds=1800)
    value=transport.closed_actor(pub/'owned-job',expected,limits)
    need(value['natural_success'] is True and value['result']==read(pub/'owner.json'),'real_closed544_actor_positive')
    faults=[]
    for label,identity,budget in [('pid',dict(expected,pid=9057),limits),
        ('creation',dict(expected,creation_filetime='134414225250242389'),limits),
        ('wall',expected,dict(limits,maximum_wall_seconds=1799))]:
        try:transport.closed_actor(pub/'owned-job',identity,budget)
        except ValueError as error:faults.append(dict(field=label,rejected=True,reason=str(error)))
        else:raise ValueError('P8_reading555_wrong_closed_actor_accepted_'+label)
    try:contract.terminal(D/'NativeChecks/p8-peer-numeric537-n14-span25-r01-01')
    except ValueError as error:faults.append(dict(field='other_native_kind537',rejected=True,reason=str(error)))
    else:raise ValueError('P8_reading555_other_Native_kind_accepted')
    try:contract.terminal(D/'NativeChecks/p8-traincal541-n14-span50-r01-seq-01')
    except ValueError as error:faults.append(dict(field='other_TrainCal_span50',rejected=True,reason=str(error)))
    else:raise ValueError('P8_reading555_original_span50_wrongly_accepted_as_span100')
    need(len(faults)==5,'six_real_closed_metadata_checks')
    save(OUT/'closed-helper-checks.json',dict(complete=True,positive_actual544=value['identity'],negative_controls=faults,
        actual_checks=6,whole551_contract_attested=False,models_executed=False))


def wait_publication(seconds):
    deadline=time.monotonic()+seconds;path=PRIMARY/'publication554/closed-publication.json'
    save(OUT/'waiting-for-existing-publication.json',dict(expected_path=str(path),maximum_wait_seconds=seconds,
        peer_PID_polled_from_server15=False,timeout_is_not_retry_authority=True,models_executed=False))
    while True:
        if path.is_file():
            try:value=read(path)
            except (OSError,ValueError,json.JSONDecodeError):value=None
            if value is not None:
                need(value['complete'] is True,'closed554_publication_refusal');return
        need(time.monotonic()<deadline,'whole_publication_wait_exhausted_no_retry_authority');time.sleep(2)


def source_bytes(contract):
    for directory,commit,bc in [(PRIMARY/'execution-context',contract.SOURCE551,contract.BIN551),
        (PRIMARY/'publication554/execution-context',contract.SOURCE554,contract.BIN554)]:
        source=read(directory/'source.json');need(source['root_commit']==commit and source['bin_commit']==bc,'actual_source_pair')
        for row in source['files']:
            need((directory/row['name']).read_bytes()==blob(commit,row['workspace_path']),'every_original_actor_source_Git_blob')
        need((directory/'protocol.json').read_bytes()==blob(bc,source['policy_workspace_path'],helper.CACHE/'Bin'),'every_original_actor_protocol_Git_blob')


def worker():
    state=dict(complete=False,finished=False,models_executed=False,Native_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,TrainCalTest_replayed=False,threshold_selected=False,
        quantity_settled=False,whole_TrainCal_semantics_read=False,full_P8_accepted=False)
    try:
        own,p,transport,contract,sealer=declaration();qualify_helpers(transport,contract)
        accepted=D/'Reviews/p8-span50-Train0-reading546-01'
        need(record(accepted/'verification.json')==dict(bytes=1489,sha256='614beab3ec538f4ecc087801814462657c2616c37e4c44a81419179b53f4cf32') and
            read(accepted/'verification.json')['complete'] is True and natural(read(accepted/'owner.json')),'accepted_actual_negative546_prefix')
        need((OWN/'p8_scientific_parent_reading.py').read_bytes()==blob(p['qualified_negative_Train_reader_root'],
            'Scripts/StructTrain/AxoneTimeLearner/p8_scientific_parent_reading.py'),'qualified_negative_terminal_prefix_parent_reader')
        wait_publication(p['maximum_wait_seconds']);status=contract.terminal(PRIMARY);source_bytes(contract)
        save(OUT/'actual-closed-archive-status.json',status)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,runtime_content_identity,digest_json
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        before_sdk=source_closure(SDK);manifest=read(PRIMARY/'runtime.json')
        need(before_sdk==manifest['source_closure'] and runtime_content_identity(manifest)==manifest['runtime_identity'] and
            digest_json(manifest['runtime_identity'])==contract.FP,'same_scientific_runtime_identity_and_clean_SDK')
        claim=read(PRIMARY/'first-native-claim.json');central=D/'PrimaryClaims/P8PrivateTrainCal'/contract.KEY/'first-native-claim.json'
        need(record(central)==record(PRIMARY/'first-native-claim.json'),'original_permanent_physical_claim')
        ticket=claim['capacity_admission']['ticket'];ticket_path=D/'Reservations/MainDisk'/(contract.ATTEMPT+'.json')
        need(read(ticket_path)==ticket and record(ticket_path)==claim['capacity_admission']['ticket_record'] and
            ticket['reserved_bytes']==8*GIB and ticket['attempt_id']==contract.ATTEMPT,'original550_quantity_ticket_no_new_reserve')
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        pool.admit(ticket_path,case_id=contract.CASE,root_commit=ticket['root_commit'],storage_id=ARCHIVE,minimum_bytes=8*GIB)
        arguments=dict(data_root=D,archive_id=ARCHIVE,maximum_bytes=p['maximum_archive_bytes'],maximum_files=p['maximum_archive_files'])
        pointer_path=D/'Seals'/contract.ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():sealer.seal(SimpleNamespace(**arguments,attempt=PRIMARY,role='native',seal_id=contract.ATTEMPT))
            sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        pointer=read(pointer_path);settlement=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'closed_quantity_inside_original_reservation')
        save(OUT/'quantity-settlement.json',dict(complete=True,ticket=ref(ticket_path),pointer=ref(pointer_path),settlement=settlement));state['quantity_settled']=True
        need(status['positive_closed_Native_evidence_complete'] is True,'archived_closed_negative_has_no_complete_TrainCal_capture_do_not_replay')
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        gate=read(PRIMARY/'native-gate/result.json');need(audit_junit(PRIMARY/'native-gate/native.xml',[contract.ID],full_names=True)==gate['inventory'],
            'actual_one_scientific_JUnit_body')
        process=PRIMARY/'native-gate/process';identity=read(process/'owned-process.json')
        ready=dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],creation_filetime=identity['creation_filetime'])
        need(read(process/'capture-ready.json')==ready and read(process/'capture-ack.json')==dict(ready,kind='native_runtime_capture_ack'),
            'actual_peer_late_handshake')
        mappings,boundary=read(process/'loaded-files.json'),read(process/'boundary-loaded-files.json')
        need(read(process/'partial-loaded-files.json')==mappings and all(row in mappings for row in boundary) and
            len(mappings)==read(process/'result.json')['observed_module_files'],'actual_peer_mapping_set_not_cross_host_PID_query')
        before,after=[read(PRIMARY/'native-gate'/name) for name in ('data-inputs-before.json','data-inputs-after.json')]
        need(before==after and before['source_bytes_unchanged'] is before['staged_bytes_unchanged'] is True,'original_and_staged_inputs_unchanged')
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_reader_context')
        prefix=load('P8_reading555_qualified526',entry);prefix.reader_context();sys.path.insert(0,str(OWN))
        load('p8_peer_store_relocation',OWN/'p8_peer_store_relocation.py')
        parent=load('P8_reading555_parent',OWN/'p8_scientific_parent_reading.py')
        condition=read(PRIMARY/'inputs/runtime-case.json');origin=Path(read(PRIMARY/'peer-transport554.json')['origin'])/'native-gate/native/P8ScientificCalStore'
        reading=parent.read_parent(PRIMARY/'native-gate/native/P8ScientificTrainCal',condition,OUT,original_store_root=str(origin))
        need(reading['whole_TrainCal_data_semantics_read'] is True,'whole_actual_TrainCal_all_positive_and_negative_outcomes_preserved')
        save(OUT/'independent-whole-TrainCal-reading.json',reading)
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        need(source_closure(SDK)==before_sdk and contract.terminal(PRIMARY)==status,'entire_primary_and_SDK_unchanged_after_full_reading')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_audit_output_budget')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],whole_TrainCal_semantics_read=True,
            training=reading['training'],calibration=reading['calibration'],Cal_dense_scalars=reading['Cal_dense_scalars'],
            actual_reading=ref(OUT/'independent-whole-TrainCal-reading.json'),pointer=ref(pointer_path),
            independent_Test_still_required=True,threshold_selected_by_this_reader=False,native_cold_import_performed=False)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_existing_whole_TrainCal_reading');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_reading555_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=129600) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
