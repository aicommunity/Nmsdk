"""Copy only the five already closed Train files of live541 to identified15E.

No scientific decoding on the peer, no whole-process closure claim, no Native
or model replay. Full Train/Cal publication542 continues independently.
"""
import ctypes
import importlib.util
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer544-source-01'
spec=importlib.util.spec_from_file_location('P8_peer544_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
spec=importlib.util.spec_from_file_location('P8_peer544_transport',OWN/'p8_peer_closed_transport.py')
transport=importlib.util.module_from_spec(spec);sys.modules[spec.name]=transport;spec.loader.exec_module(transport)
PeerControl,load=support.PeerControl,support.load
need,read,record,ref,save,natural=(getattr(transport,n) for n in ('need','read','record','ref','save','natural'))
MIB,GIB=support.MIB,support.GIB
PRIMARY=C/'p8-peer541-ryzen7-5825u-01'
SOURCE541='b0a66e59586232e873ff528879006a0fbfc07d26'
BIN541='bb4ca727284137eba8542b97131de988a144ca93'
PHYSICAL='88446329c280f6cb0e7c41889cef9b824184d49ebcf36f1be1851d7a524b1591'
FP='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
FILES=['initial-fingerprints.json.zlib','train0.csv.qcf','train0.json.zlib',
    'training-report.json.zlib','training-windows.json.zlib']
POLICY=dict(kind='axone_P8_peer544_closed_training_prefix',schema_version=1,node='RYZEN7-5825U',
    actual_parent_root=SOURCE541,actual_parent_bin=BIN541,physical_execution_sha256=PHYSICAL,
    expected_runtime_fingerprint=FP,expected_native_pid=23484,expected_native_creation_filetime='134414189054514337',
    expected_native_job='Local\\TimeLearner-40efce3f-7226-49dc-9be4-e2bdf0fc1b7d',
    closed_training_files=FILES,maximum_training_bytes=16*MIB,
    central_relative='Reviews/p8-span50-Train0-prefix544-01',
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,
    new_reservations_allowed=False,whole_TrainCal_closure_attested=False,scientific_reading_attested=False,
    full_P8_accepted=False,limits=dict(memory_bytes=GIB,maximum_processes=16,maximum_wall_seconds=1800))
ctx=PeerControl(544,Path(__file__),POLICY,source_files=5)


def native_observation():
    identity=read(PRIMARY/'native-gate/process/owned-process.json')
    need(identity['pid']==POLICY['expected_native_pid'] and identity['creation_filetime']==POLICY['expected_native_creation_filetime'] and
        identity['job_name']==POLICY['expected_native_job'] and identity['runtime_fingerprint']==FP,'original_actual_native_identity')
    result=PRIMARY/'native-gate/process/result.json'
    if result.is_file():
        value=read(result);need(value['all_processes_closed'] is True and
            value['process_times']['creation_filetime']==identity['creation_filetime'] and value['job_name']==identity['job_name'],
            'actual_closed_original_actor')
        return dict(identity=identity,closed_result=value,whole_TrainCal_accepted=False)
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    windows=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True);opening=kernel.OpenProcess
    opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    handle=opening(0x1000|0x100000,False,identity['pid']);need(bool(handle),'actual_native_handle')
    try:
        actual=windows.identity(handle);need(actual['creation_filetime']==identity['creation_filetime'],'PID_reused')
        status=windows.wait(handle,0);need(status in (0,258),'actual_handle_status')
        return dict(identity=identity,actual_identity=actual,handle_signaled=status==0,whole_TrainCal_accepted=False)
    finally:windows.close(handle)


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,whole_TrainCal_closure_attested=False,
        scientific_reading_attested=False,full_P8_accepted=False)
    try:
        own,p=ctx.declaration();parent_own=C/'p8-peer541-source-01';entry=parent_own/'run-span50-peer-traincal541.py'
        need(entry.read_bytes()==ctx.blob(parent_own/'git-receiver',SOURCE541,
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer541/run-span50-peer-traincal541.py') and
            entry.read_bytes()==(C/entry.name).read_bytes(),'actual_original_source541')
        parent=load('P8_peer544_actual541',entry);parent.ctx.out=ctx.out/'parent-source-reading';parent.ctx.out.mkdir(exist_ok=False)
        original,_=parent.ctx.declaration();need(original['root_commit']==SOURCE541 and original['bin_commit']==BIN541,'original_source_pair')
        root=parent.shared_root();_,_,config,_,claim=parent.basis(root,original,claim_absent=False)
        need(record(claim)==record(PRIMARY/'first-native-claim.json') and read(claim)['physical_execution_sha256']==PHYSICAL,
            'same_permanent_claim_no_new_claim')
        observations=[native_observation()];source=PRIMARY/'native-gate/native/P8ScientificTrainCal'
        rows={name:record(source/name) for name in FILES};total=sum(v['bytes'] for v in rows.values())
        need(total<=p['maximum_training_bytes'],'finite_closed_prefix')
        target=root/p['central_relative'];need(not target.exists(),'fresh_prefix_destination');target.mkdir(exist_ok=False)
        dest=target/'primary';dest.mkdir(exist_ok=False)
        for name,value in rows.items():transport.copy_new(source/name,dest/name,value)
        context=target/'execution-context';context.mkdir(exist_ok=False)
        for row in original['files']:
            transport.copy_new(parent_own/row['name'],context/row['name'],{k:row[k] for k in ('bytes','sha256')})
        for name in ('source.json','protocol.json','source-packet-verification.json'):
            transport.copy_new(parent_own/name,context/name,record(parent_own/name))
        extra={'configuration.json':config,'first-native-claim.json':PRIMARY/'first-native-claim.json',
            'runtime.json':PRIMARY/'runtime.json','native-identity.json':PRIMARY/'native-gate/process/owned-process.json',
            'native-request.json':PRIMARY/'native-gate/process/request.json'}
        copied={}
        for name,path in extra.items():
            copied[name]=record(path);need(copied[name]['bytes']<=MIB,'bounded_original_context')
            transport.copy_new(path,context/name,copied[name])
        observations.append(native_observation());need({n:record(source/n) for n in FILES}==rows,'closed_prefix_stable_after_copy')
        manifest=dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],execution_node=ctx.node,
            actual_parent_root=SOURCE541,actual_parent_bin=BIN541,original_source=original,
            origin=str(source),authoritative_destination=str(D/p['central_relative']),files=rows,total_training_bytes=total,
            context_files=copied,observations=observations,physical_execution_sha256=PHYSICAL,runtime_fingerprint=FP,
            whole_TrainCal_closure_attested=False,scientific_reading_attested=False,Native_replayed=False,
            new_claims_created=False,new_reservations_created=False,full_P8_accepted=False)
        save(target/'prefix-transport544.json',manifest)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            central_relative=p['central_relative'],training_files=len(rows),training_bytes=total)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    result=ctx.run()
    if result==0:
        parent=load('P8_peer544_shared_lookup',C/'p8-peer541-source-01/run-span50-peer-traincal541.py');parent.ctx.out=ctx.out
        target=parent.shared_root()/POLICY['central_relative']/'publication544';target.mkdir(exist_ok=False)
        rows,total=transport.inventory(ctx.out,8*MIB,256)
        for name,value in rows.items():transport.copy_new(ctx.out/name,target/name,value)
        source=target/'execution-context';source.mkdir(exist_ok=False);own=read(OWN/'source.json')
        for name in [r['name'] for r in own['files']]+['source.json','protocol.json','source-packet-verification.json']:
            transport.copy_new(OWN/name,source/name,record(OWN/name))
        save(target/'closed-publication.json',dict(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            files=rows,total_bytes=total,actual_closed_worker=read(ctx.out/'owner.json'),models_executed=False,
            whole_TrainCal_closure_attested=False))
    return result


if __name__=='__main__':raise SystemExit(main())
