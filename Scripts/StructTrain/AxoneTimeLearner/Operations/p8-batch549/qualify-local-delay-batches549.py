"""Read two consecutive actual local batches in four retained P5 cases.

Reuses accepted548 measured first-window increments; reads the next complete
feedback/dense window with the qualified548 reader. No Native/model replay.
"""
import ast
import copy
import json
import math
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import traceback

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-batch549-source-01'
OUT=D/'Reviews/p8-local-batch549-qualification-01'
JOB=C/'p8-batch549-job-01'
ACCEPTED=D/'Reviews/p8-local-feedback548-qualification-01'
SOURCE548='7288955e524f18eebb99948836e176a5f0365d7a'
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_batch549_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_batch549_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_batch549_source' and len(own['files'])==3,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_local_batch549_qualification',schema_version=1,node='AQUA3060',
        actual_source_attempt='p5-local-span50-full-0a8795fa-01',qualified_feedback548_root=SOURCE548,
        cases=4,consecutive_batches_per_case=2,positive_batches=8,actual_fault_controls=24,total_checks=32,
        reused_accepted_feedback_windows=4,newly_read_retained_feedback_windows=4,newly_read_paired_scalars=2640088,
        maximum_output_bytes=64*MIB,Native_allowed=False,models_allowed=False,compiler_allowed=False,
        new_claims_allowed=False,new_reservations_allowed=False,new_P8_local_Train_attested=False,
        whole_local_training_reader_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800)),'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def actual_models(before,after,identity):
    for item in (before,after):
        need(identity(item['tree_model_identity'])==item['identity']['tree_sha256'] and
            identity(item['receiver_model_identity'],4)==item['identity']['receiver_sha256'],'actual_full_typed_model_images')
    need(before['receiver_model_identity']==after['receiver_model_identity'] and before['identity']['source']==after['identity']['source'] and
        before['identity']['paths']==after['identity']['paths'] and before['identity']['root_order']==after['identity']['root_order'],
        'static_receiver_source_and_root_order')
    ticks=[];masked=[]
    for item in (before,after):
        tree=copy.deepcopy(item['tree_model_identity']['model']);nodes={v['path']:v for v in tree['nodes']};values=[]
        for i in range(4):
            scalar=nodes['$.Leaf'+str(i+1)+'.Delay1']['parameters']['DelayTime']
            need(scalar['binding'] is False and scalar['data']['type']=='binary64','actual_unbound_delay_bits')
            seconds=struct.unpack('>d',bytes.fromhex(scalar['data']['value']))[0];tick=math.floor(seconds*20000)
            need(math.isfinite(seconds) and 1<=tick<=12000,'delay_ticks_from_actual_physics');values.append(tick)
            if i<3:scalar['data']['value']='<owned-private-delay-value>'
        ticks.append(values);masked.append(tree)
    need(masked[0]==masked[1] and ticks[0][3]==ticks[1][3],'all_unowned_physics_and_fixed_reference_unchanged')
    need(ticks[0]==before['delay_before_ticks'] and ticks[1]==before['delay_after_ticks']==after['delay_before_ticks'],'observed_actual_batch_readback')
    return ticks


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,new_P8_local_Train_attested=False,
        whole_local_training_reader_attested=False,full_P8_accepted=False)
    try:
        own,p=declaration();need(shutil.disk_usage(D).free>8*GIB+p['maximum_output_bytes'],'derivative_cache_space')
        need(record(ACCEPTED/'verification.json')==dict(bytes=951,sha256='f6cd27ffc623e1160d12987d24e18510df6b39a82a0f1ca0b6581d4c7b89e73b') and
            read(ACCEPTED/'verification.json')['complete'] is True and natural(read(ACCEPTED/'owner.json')) and
            record(ACCEPTED/'actual-feedback-checks.json')==dict(bytes=20785,sha256='43c74a9cefb48d4cd0893d5e298ad134f5939d8469fd53f3fb2ffe50bc6e2671'),
            'accepted_closed_actual548_measurements')
        accepted=read(ACCEPTED/'actual-feedback-checks.json')
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_context')
        prefix=load('P8_batch549_qualified526',entry);prefix.reader_context()
        paths=C/'p8-feedback548-source-01'
        for name,scope in [('qualify-local-feedback548.py','Operations/p8-feedback548/qualify-local-feedback548.py'),
            ('p8_local_feedback_reading.py','p8_local_feedback_reading.py')]:
            need((paths/name).read_bytes()==blob(SOURCE548,'Scripts/StructTrain/AxoneTimeLearner/'+scope),'qualified548_payload_and_feedback_helpers')
        source=load('P8_batch549_source548',paths/'qualify-local-feedback548.py')
        feedback=load('P8_batch549_feedback548',paths/'p8_local_feedback_reading.py')
        batch=load('P8_batch549_batch',OWN/'p8_local_batch_reading.py')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
        from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import identity
        from p8_scientific_dense_reading import read_window
        before_sdk=source_closure(SDK);results=[];faults=[]
        old_core=['tick','time','source']+['path'+str(i) for i in range(1,5)]+['soma'+str(i) for i in range(1,5)]+['lt_input','lt_decision','lt_output','neuron_output']
        new_core=['tick','time','source']+['R01_terminal'+str(i) for i in range(4)]+['R01_soma'+str(i) for i in range(4)]+['R01_lt_input','R01_output','R01_lt_output','R01_lt_potential']
        old_feedback=['tick','time','feedback_origin']+['feedback'+str(i) for i in range(1,5)]
        new_feedback=['tick','time','feedback_origin']+['feedback'+str(i) for i in range(4)]
        for saved in accepted['positive_windows']:
            path=Path(saved['source_study']['path']);need(record(path)=={k:saved['source_study'][k] for k in ('bytes','sha256')},'same_accepted_source_study')
            folder=path.parent;study=read(path);rows={v['path']:v for v in study['artifacts']}
            condition=json.loads(source.payload(folder,rows['condition.json']));report=json.loads(source.payload(folder,rows['training.json.zlib']))
            need(condition['frequency_hz']==report['frequency_hz']==20000 and condition['maximum_delay_ticks']==12000 and
                report['rules']==[condition['rule']]*4 and condition['learning_presentations']>=2,'same_published_P5_local_batch_domain')
            latent=list(map(float,condition['initial_delay_ticks']));epoch=0
            for step in range(2):
                ordinal=4+step;index=study['index'][ordinal];following=study['index'][ordinal+1]
                need(index['id']=='train'+str(ordinal) and following['id']=='train'+str(ordinal+1),'consecutive_actual_windows')
                before=json.loads(source.payload(folder,index['evidence']));after=json.loads(source.payload(folder,following['evidence']))
                need(before['purpose']==after['purpose']=='LocalPlasticity' and before['capture_complete'] is before['packet_preserved'] is True,
                    'complete_actual_local_plasticity_window')
                if step==0:
                    need(index['evidence']==saved['source_evidence'] and index['trace']==saved['source_physical'] and
                        index['feedback_trace']==saved['source_feedback'],'same_accepted548_first_local_window')
                    increments=saved['reading']['increments_s'];new_reading=None
                else:
                    raw,tokens=source.adapt(source.payload(folder,index['trace']),old_core,new_core,list(range(12))+[14,13,12])
                    back,back_tokens=source.adapt(source.payload(folder,index['feedback_trace']),old_feedback,new_feedback,list(range(7)))
                    fixture=OUT/saved['case_id'];fixture.mkdir(exist_ok=False)
                    reference=dict(samples=30001,dense=source.framed(fixture,'physical.csv.qcf',raw),feedback=source.framed(fixture,'feedback.csv.qcf',back))
                    read_window(fixture,reference,['R01'],condition['expected_source_ticks'])
                    new_reading=feedback.read_feedback_window(fixture,reference,['R01'],'R01',mode=condition['method'],
                        teacher_events=condition['expected_teacher_front_ticks'] if condition['method']=='physical_teacher' else None,
                        rules=report['rules'],event_journal=report['journal'][ordinal]['local_events'],plastic_phase=True,feedback_delay_ticks=40)
                    increments=new_reading['increments_s']
                ticks=actual_models(before,after,identity);edit=report['edit_journal'][step]
                before_revision,after_revision=digest(before['identity']),digest(after['identity'])
                need(before['evidence']['prepared']['base_model_revision']==before_revision and
                    after['evidence']['prepared']['base_model_revision']==after_revision,'actual_revision_from_full_native_model')
                kwargs=dict(increments_s=increments,before_ticks=ticks[0],after_ticks=ticks[1],latent_ticks=latent,epoch=epoch,
                    before_revision=before_revision,after_revision=after_revision,plasticity_enabled=condition['plasticity_enabled'],learning_presentation=step+1)
                checked=batch.audit_batch(edit,**kwargs)
                for label in ('invented_retained_fraction','fixed_reference_delay_edit','invented_result_revision'):
                    changed=copy.deepcopy(edit)
                    if label=='invented_retained_fraction':changed['latent_ticks'][0]+=.25
                    elif label=='fixed_reference_delay_edit':changed['after_ticks'][3]+=1
                    else:changed['resulting_revision']='0'*64
                    try:batch.audit_batch(changed,**kwargs)
                    except ValueError as error:faults.append(dict(case_id=saved['case_id'],batch=step+1,field=label,rejected=True,reason=str(error)))
                    else:raise ValueError('P8_batch549_actual_fault_accepted_'+label)
                results.append(dict(case_id=saved['case_id'],batch=step+1,reading=checked,actual_next_feedback_reading=new_reading,
                    before_evidence=index['evidence'],after_evidence=following['evidence'],source_study=saved['source_study'],
                    all_unowned_typed_physics_unchanged=True,first_feedback_reading_reused_from548=step==0))
                latent,epoch=checked['latent_ticks'],checked['epoch']
            need(record(path)=={k:saved['source_study'][k] for k in ('bytes','sha256')},'actual_source_study_unchanged')
        need(len(results)==8 and len(faults)==24 and source_closure(SDK)==before_sdk,'eight_actual_batches_and_twentyfour_faults_SDK_unchanged')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_derivative_cache_budget')
        save(OUT/'actual-batch-checks.json',dict(complete=True,positive_batches=results,negative_controls=faults,actual_checks=32,
            original548_proof=ref(ACCEPTED/'verification.json'),accepted548_measurements_reused=True,
            new_P8_local_Train_attested=False,whole_local_training_reader_attested=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_checks=32,
            positive_batches=8,actual_fault_controls=24,newly_read_paired_scalars=2640088,
            consecutive_fractional_state_and_frozen_controls_checked=True,checks=ref(OUT/'actual-batch-checks.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_retained_batch_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_batch549_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
