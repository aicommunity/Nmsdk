"""Relocate the unstarted480 case without replacing its bytes or8GiB ticket.

This is bounded metadata only. The historical n14 attempt name remains the
capacity/seal identity; an explicit placement sidecar declares actual MINIPC.
"""
import ast
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-peer588-source-01'
OUT=D/'Reviews/p8-minipc-span480-placement588-01'
JOB=C/'p8-peer588-job-01'
CASE='p8s_span480_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal583-n14-span480-r01-seq-01'
KEY='35b23993c419c29e47f530d3e93ea88738e355c9b0c9d2f556d89246d933ecb0'
BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/'
CONFIG=BASE+'actual-TrainCal-inputs-v1/'+CASE+'-583-n14.json'
PLACEMENT=BASE+'platform-placement-v1/'+CASE+'-588-n8.json'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration'
REALM='686dbaf1267f2844f9eab939038617f0e9f7ae5c'
MIB,GIB=1024**2,1024**3
POLICY=dict(kind='axone_P8_minipc_span480_placement588',schema_version=1,node='AQUA3060',
    previous_execution_node='RYZEN7-5825U',execution_node='MINIPC',case_id=CASE,attempt_id=ATTEMPT,
    physical_execution_sha256=KEY,runtime_fingerprint=FP,native_ID=ID,original_configuration=CONFIG,
    generated_placement_workspace_path=PLACEMENT,existing_reserved_bytes=8*GIB,
    new_reservations_allowed=False,Native_allowed=False,models_allowed=False,compiler_allowed=False,
    first_claim_consumption_allowed=False,original_inputs_or_runtime_case_mutation_allowed=False,
    qualified581_runtime_required=True,compiled_fixture_context_required=True,numerical586_required=True,
    independent_Test_admitted=False,automatic_native_retry_allowed=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800))


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_placement588_helper515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_placement588_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=MIB and Path(path).parent==OUT,'bounded_own_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_peer588_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'exact_source')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],
        capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==POLICY,'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_reservations_created=False,first_physical_claim_consumed=False,original_configuration_changed=False,
        original_ticket_changed=False,scientific_dispatch_performed=False,full_P8_accepted=False)
    try:
        own,p=declaration()
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        old=D/'Reviews/p8-span480-peer582-admission-01';v=read(old/'verification.json');owner=read(old/'owner.json')
        need(v['complete'] is True and v['first_physical_claim_consumed'] is False and natural(owner) and
            v['producer_root']=='10e979be501a8166c4392ea39584e2e25805dfb3' and
            v['producer_bin']=='14fee5fef141fc6314706c7e987ffb46e87f580e' and
            owner==read(C/'p8-peer582-job-01/result.json') and
            owner['process_times']['creation_filetime']=='134414554825266324' and
            owner['process_times']['exit_filetime']=='134414555366471296','actual_closed582_metadata_only')
        old_admission=old/'peer-admission.json';config=old/'runtime-case.json'
        need(record(old_admission)==dict(bytes=4462,sha256='98002a8bb7e547dd4af65bafca2be37ba0a1b75e9534f7bd7256cf5791a29d11') and
            record(config)==dict(bytes=39709,sha256='bd7b55930cf8c34e04a230eb91b4d5888366e129fd89506368127b2d441b032c') and
            config.read_bytes()==blob(own['bin_commit'],CONFIG,helper.CACHE/'Bin'),'original_published582_bytes')
        admission=read(old_admission);condition=read(config)
        need(admission['execution_node']=='RYZEN7-5825U' and admission['case_id']==condition['id']==condition['native_case_id']==CASE and
            admission['attempt_id']==condition['native_attempt_id']==ATTEMPT and admission['physical_execution_sha256']==
            condition['planned_physical_execution_sha256']==KEY and admission['scientific_runtime_fingerprint']==FP and
            admission['native_ID']==ID and condition['independent_Test_available_to_training'] is False,'unchanged_original_case')
        ticket=D/'Reservations/MainDisk'/(ATTEMPT+'.json');ticket_record=record(ticket)
        need(ticket_record==dict(bytes=776,sha256='c90c4a725c2ec441f197eba23ef6cbfc7f506c19e6879327a1e1d51164f26748') and
            read(ticket)==admission['central_capacity_admission']['ticket'] and
            admission['central_capacity_admission']==condition['actual_resource_ticket'],'same_original_reserved_ticket')
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        current=pool.admit(ticket,case_id=CASE,root_commit=REALM,
            storage_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',minimum_bytes=8*GIB)
        numeric=D/'Reviews/p8-minipc-numerical586-reading-01';q=read(numeric/'verification.json');qowner=read(numeric/'owner.json')
        need(record(numeric/'verification.json')==dict(bytes=1255,sha256='e4df2a758634de79d0e066f322cd4cfd0989d7265958463df34e110202a86504') and
            q['complete'] is q['quantity_settled'] is q['numerical_equivalence_for_one_window'] is True and natural(qowner) and
            qowner==read(C/'p8-peer586-job-01/result.json') and
            qowner['process_times']['creation_filetime']=='134414576249015577' and
            qowner['process_times']['exit_filetime']=='134414577641435855','actual_closed586_full_bit_equivalence')
        need(record(numeric/'numerical-comparison.json')==dict(bytes=4304,
            sha256='5d006ec73a25a5448661ffebc90a1e3541154214426ba5e17bc88501cba7a007'),'exact_full_bit_comparison')
        claim=D/'PrimaryClaims/P8PrivateTrainCal'/KEY/'first-native-claim.json'
        need(str(claim)==admission['first_claim'] and not claim.parent.exists(),'unstarted_physical_identity')
        placement=dict(kind='axone_P8_explicit_native_placement',schema_version=1,complete=True,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],execution_node='MINIPC',previous_execution_node='RYZEN7-5825U',
            reason='user_requested_server14_memory_hold',supersedes_execution_node_only=True,
            original_attempt_name_retained_for_capacity_and_sealing=True,case_id=CASE,attempt_id=ATTEMPT,
            physical_execution_sha256=KEY,runtime_fingerprint=FP,native_ID=ID,execution_SDK_root=support_root(),
            previous_admission=ref(old_admission),original_configuration=ref(config),original_configuration_workspace_path=CONFIG,
            capacity_ticket=ref(ticket),current_capacity_admission=current,receiver_reference=admission['receiver_reference'],
            first_claim=str(claim),first_claim_consumed=False,new_reservation_created=False,
            numerical_qualification=ref(numeric/'verification.json'),qualified581_runtime_required=True,compiled_fixture_context_required=True,
            native_limits=admission['native_limits'],outer_limits=admission['outer_limits'],primary_limits=admission['primary_limits'],
            independent_Test_admitted=False,automatic_native_retry_allowed=False,full_P8_accepted=False)
        value=save(OUT/'placement.json',placement)
        need(record(ticket)==ticket_record and record(config)==dict(bytes=39709,
            sha256='bd7b55930cf8c34e04a230eb91b4d5888366e129fd89506368127b2d441b032c') and not claim.parent.exists(),'originals_and_claim_unchanged')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],placement=value,
            generated_config_workspace_path=PLACEMENT,physical_execution_sha256=KEY,capacity_ticket=ref(ticket),
            original_runtime_case=ref(config),new_execution_node='MINIPC',peer_resource_preflight_and_own_host_slots_still_required=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def support_root():return 'fd6950fad4623217ed9661ad6aca8c5d676f0c8e'


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'one_unstarted_case_placement');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_placement588_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
