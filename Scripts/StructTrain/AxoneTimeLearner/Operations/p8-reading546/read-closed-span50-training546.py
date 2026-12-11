"""Independently reconstruct the complete closed541 Train prefix on15.

No Native, simulation, training, calibration, threshold selection or Test.
Whole Train/Cal closure/export/provenance remains outside this prefix audit.
"""
import ast
import copy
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
OWN=C/'p8-reading546-source-01'
OUT=D/'Reviews/p8-span50-Train0-reading546-01'
JOB=C/'p8-reading546-job-01'
PREFIX=D/'Reviews/p8-span50-Train0-prefix544-01'
SOURCE541='b0a66e59586232e873ff528879006a0fbfc07d26'
BIN541='bb4ca727284137eba8542b97131de988a144ca93'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_reading546_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_reading546_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_reading546_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_closed_span50_training546_reading',schema_version=1,node='AQUA3060',
        parent_root=SOURCE541,parent_bin=BIN541,prefix='p8-span50-Train0-prefix544-01',
        training_windows=1,receivers=1,frequency_hz=20000,samples=30001,dense_scalars=450015,
        actual_fault_controls=4,models_allowed=False,Native_allowed=False,compiler_allowed=False,
        new_claims_allowed=False,TrainCal_replay_allowed=False,threshold_selection_allowed=False,
        whole_TrainCal_accepted=False,full_P8_accepted=False,
        limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=3600)),'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def immutable_prefix():
    transport=read(PREFIX/'prefix-transport544.json');pub=PREFIX/'publication544';closed=read(pub/'closed-publication.json')
    need(transport['complete'] is True and transport['actual_parent_root']==SOURCE541 and transport['actual_parent_bin']==BIN541 and
        transport['producer_root']=='b5a3e040a832faa71c37102ae7245e458c796331' and
        transport['producer_bin']=='cd4412d7f9a95626f853af5dbd11f0f0cdb53eb8' and
        transport['execution_node']=='RYZEN7-5825U' and transport['authoritative_destination']==str(PREFIX) and
        transport['physical_execution_sha256']=='88446329c280f6cb0e7c41889cef9b824184d49ebcf36f1be1851d7a524b1591' and
        transport['runtime_fingerprint']=='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c' and
        transport['whole_TrainCal_closure_attested'] is transport['scientific_reading_attested'] is transport['Native_replayed'] is False,
        'actual_readonly_prefix_scope')
    need(closed['complete'] is True and closed['producer_root']==transport['producer_root'] and
        closed['producer_bin']==transport['producer_bin'] and natural(closed['actual_closed_worker']) and
        read(pub/'owner.json')==read(pub/'owned-job/result.json')==closed['actual_closed_worker'] and
        read(pub/'verification.json')['complete'] is True,'actual_closed544_worker')
    for name,value in closed['files'].items():
        path=Path(name);need(not path.is_absolute() and '..' not in path.parts,'relative_receipt');need(record(pub/path)==value,'every_publication_receipt')
    context=PREFIX/'execution-context';source=read(context/'source.json')
    need(source==transport['original_source'] and source['root_commit']==SOURCE541 and source['bin_commit']==BIN541 and len(source['files'])==5,
        'actual541_source_descriptor')
    for row in source['files']:
        path=context/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(SOURCE541,row['workspace_path']),'every_original541_Git_source')
    need((context/'protocol.json').read_bytes()==blob(BIN541,source['policy_workspace_path'],helper.CACHE/'Bin'),'original541_protocol')
    for name,value in transport['context_files'].items():need(record(context/name)==value,'every_original_context_file')
    need(record(context/'configuration.json')==dict(bytes=39809,sha256='7304a3e32e983b3bf4a8783614b9dfa5eceb2319c33340854df0fa07517596c2'),
        'exact_prespecified_runtime_case')
    condition=read(context/'configuration.json');primary=PREFIX/'primary'
    need(set(transport['files'])=={p.name for p in primary.iterdir()}=={'initial-fingerprints.json.zlib','train0.csv.qcf',
        'train0.json.zlib','training-report.json.zlib','training-windows.json.zlib'},'exact_closed_prefix_namespace')
    for name,value in transport['files'].items():need(record(primary/name)==value,'every_closed_training_file')
    claim=read(context/'first-native-claim.json');identity=read(context/'native-identity.json')
    need(claim['producer_root']==SOURCE541 and claim['producer_bin']==BIN541 and
        claim['physical_execution_sha256']==transport['physical_execution_sha256'] and
        identity['pid']==23484 and identity['creation_filetime']=='134414189054614337' and
        identity['job_name']=='Local\\TimeLearner-40efce3f-7226-49dc-9be4-e2bdf0fc1b7d','actual_original_claim_identity')
    return transport,condition,primary


def worker():
    state=dict(complete=False,finished=False,models_executed=False,Native_executed=False,compiler_executed=False,
        new_claims_created=False,TrainCal_replayed=False,threshold_selected=False,whole_TrainCal_accepted=False,
        full_P8_accepted=False,full_physical_trace_read=False,managed_training_semantics_accepted=False)
    try:
        own,p=declaration();transport,condition,primary=immutable_prefix()
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_context')
        prefix=load('P8_reading546_qualified526',entry);prefix.reader_context()
        parent_path=OWN/'p8_scientific_parent_reading.py'
        need(parent_path.read_bytes()==blob(own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/p8_scientific_parent_reading.py'),'declared546_parent_reader')
        parent=load('P8_reading546_parent',parent_path)
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from p8_scientific_artifact_reading import json_record
        from p8_scientific_dense_reading import read_window,same_events
        before_sdk=source_closure(SDK)
        initial=prefix.closed_json(primary/'initial-fingerprints.json.zlib');report=prefix.closed_json(primary/'training-report.json.zlib')
        references=prefix.closed_json(primary/'training-windows.json.zlib')['windows']
        need(len(references)==1,'one_actual_train_window');value=json_record(primary,references[0],maximum=2*MIB)
        need(references[0]['path']=='train0.json.zlib' and value['capture_complete'] is True,'one_complete_closed_train_capture')
        targets=condition['training_binding']['receiver_targets'];ids=[r['receiver_id'] for r in targets]
        need(len(ids)==1,'actual_R1_condition');ticks=targets[0]['original_row']['expected_source_ticks']
        checked=read_window(primary,value['traces'],ids,ticks);same_events(checked['source_events'],value['source_events'])
        actor=checked['receivers'][0]
        terminal_reading=parent.training_terminal_prefix(actor['terminal_events'],value['terminal_events'],checked['source_events'],
            packet_preserved=value['packet_preserved'],reasons=value['reasons'])
        faults=[]
        changed=list(ticks);changed[0]+=1
        try:read_window(primary,value['traces'],ids,changed)
        except ValueError as error:faults.append(dict(field='wrong_expected_source_tick',rejected=True,reason=str(error)))
        else:raise ValueError('P8_reading546_wrong_source_tick_accepted')
        altered=copy.deepcopy(value['terminal_events'][0]);altered.append(dict(altered[-1]))
        try:same_events(actor['terminal_events'][0],altered)
        except ValueError as error:faults.append(dict(field='invented_terminal_event',rejected=True,reason=str(error)))
        else:raise ValueError('P8_reading546_invented_terminal_event_accepted')
        altered=copy.deepcopy(value['traces']);sha=altered['dense']['stored_sha256'];altered['dense']['stored_sha256']=('0' if sha[0]!='0' else '1')+sha[1:]
        try:read_window(primary,altered,ids,ticks)
        except ValueError as error:faults.append(dict(field='wrong_primary_trace_digest',rejected=True,reason=str(error)))
        else:raise ValueError('P8_reading546_wrong_trace_digest_accepted')
        try:parent.training_terminal_prefix(actor['terminal_events'],value['terminal_events'],checked['source_events'],
            packet_preserved=value['packet_preserved'],reasons=[])
        except ValueError as error:faults.append(dict(field='negative_prefix_without_required_failure_reason',rejected=True,reason=str(error)))
        else:raise ValueError('P8_reading546_unsupported_negative_prefix_accepted')
        need(checked['samples']==p['samples'] and checked['scalars']==p['dense_scalars'] and len(faults)==4,'all_dense_scalars_and_four_controls')
        save(OUT/'physical-prefix-reading.json',dict(complete=True,reading=checked,negative_controls=faults,
            terminal_reading=terminal_reading,
            recorded_packet_preserved=value['packet_preserved'],actual_terminal_counts=[len(v) for v in actor['terminal_events']],
            actual_source_count=len(checked['source_events']),original_closed_window=ref(primary/'train0.json.zlib'),
            whole_TrainCal_accepted=False,scientific_mechanism_of_extra_events_attested=False))
        state['full_physical_trace_read']=True
        train=parent.ManagedTrainStream(condition,initial,OUT);train.consume(primary,value);result=train.finish(report)
        save(OUT/'managed-training-reading.json',dict(complete=True,reading=result,diagnostics=train.captures[ids[0]][0]['diagnostics'],
            every_actual_typed_tree_and_receiver_checked=True,whole_TrainCal_accepted=False))
        immutable_prefix();need(source_closure(SDK)==before_sdk,'original_prefix_and_clean_SDK_unchanged')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],managed_training_semantics_accepted=True,
            actual_dense_scalars=checked['scalars'],actual_terminal_counts=[len(v) for v in actor['terminal_events']],
            actual_source_count=len(checked['source_events']),training_outcomes=result['receiver_outcomes'],actual_fault_controls=4,
            physical_reading=ref(OUT/'physical-prefix-reading.json'),training_reading=ref(OUT/'managed-training-reading.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_readonly_prefix_audit');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_reading546_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=3600) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
