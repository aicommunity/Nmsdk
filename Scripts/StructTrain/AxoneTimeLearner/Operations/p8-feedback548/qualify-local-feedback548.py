"""Qualify P8 feedback reading on four sealed, actual P5 local windows.

Only headers/column order/compression are adapted in separate fixtures. Every
numeric token is retained exactly. This is format/helper qualification, not an
actual P8 local Train run or scientific acceptance of another condition.
"""
import ast
import copy
from contextlib import redirect_stdout
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import sys
import traceback
from types import SimpleNamespace
import zlib

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-feedback548-source-01'
OUT=D/'Reviews/p8-local-feedback548-qualification-01'
JOB=C/'p8-feedback548-job-01'
ATTEMPT='p5-local-span50-full-0a8795fa-01'
PRIMARY=D/'NativeChecks'/ATTEMPT
CASES=['span50_uniform_'+method for method in ('teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')]
MIB,GIB=1024**2,1024**3


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_feedback548_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_feedback548_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_feedback548_source' and len(own['files'])==4,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes');ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_local_feedback548_qualification',schema_version=1,node='AQUA3060',
        actual_source_attempt=ATTEMPT,actual_cases=CASES,actual_window_ordinal=4,
        positive_windows=4,actual_fault_controls=16,total_checks=20,samples_per_window=30001,
        dense_scalars_per_window=450015,feedback_scalars_per_window=210007,
        fixture_adaptation='P5_to_P8_headers_column_order_and_lossless_framing_only',numeric_tokens_recomputed=False,
        maximum_output_bytes=64*MIB,Native_allowed=False,models_allowed=False,compiler_allowed=False,
        new_claims_allowed=False,new_reservations_allowed=False,new_P8_local_Train_attested=False,
        whole_local_training_reader_attested=False,full_P8_accepted=False,
        limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600)),'published_scope')
    sys.path.insert(0,str(SDK));return own,p


def payload(folder,row):
    need(set(row)=={'path','encoding','raw_bytes','raw_sha256','stored_bytes','stored_sha256'} and
        0<row['raw_bytes']<=128*MIB and 0<row['stored_bytes']<=128*MIB and
        type(row['path']) is str and Path(row['path']).name==row['path'] and '..' not in row['path'],'finite_flat_source_artifact')
    path=folder/row['path'];before=record(path);need(before==dict(bytes=row['stored_bytes'],sha256=row['stored_sha256']),'actual_stored_source_bytes')
    raw=path.read_bytes()
    if row['encoding']=='qt-qcompress-zlib-v1':
        need(int.from_bytes(raw[:4],'big')==row['raw_bytes'],'source_Qt_length');decoder=zlib.decompressobj()
        decoded=decoder.decompress(raw[4:],row['raw_bytes']+1)
        need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'closed_source_Qt_stream')
    else:need(row['encoding']=='identity','source_encoding');decoded=raw
    need(len(decoded)==row['raw_bytes'] and hashlib.sha256(decoded).hexdigest()==row['raw_sha256'] and record(path)==before,'exact_raw_source_bytes')
    return decoded


def framed(folder,name,raw):
    need(len(raw)<=16*MIB,'small_format_fixture');path=folder/name;frames=0
    with path.open('xb') as stream:
        stream.write(b'AXQCF001')
        for offset in range(0,len(raw),65536):
            chunk=raw[offset:offset+65536];packed=struct.pack('>I',len(chunk))+zlib.compress(chunk,6)
            stream.write(struct.pack('>I',len(packed)));stream.write(packed);frames+=1
        stream.flush();os.fsync(stream.fileno())
    return dict(path=name,encoding='qt-qcompress-frames-v1',frame_raw_limit=65536,frame_count=frames,
        raw_bytes=len(raw),raw_sha256=hashlib.sha256(raw).hexdigest(),stored_bytes=path.stat().st_size,stored_sha256=record(path)['sha256'])


def adapt(raw,old_header,new_header,order):
    rows=csv.reader(io.StringIO(raw.decode('utf-8'),newline=''));need(next(rows,None)==old_header,'declared_original_P5_header')
    out=io.StringIO(newline='');writer=csv.writer(out,lineterminator='\n');writer.writerow(new_header)
    old_hash,new_hash=hashlib.sha256(),hashlib.sha256();count=0
    for cells in rows:
        need(len(cells)==len(old_header) and count<30001,'full_original_row_shape');changed=[cells[i] for i in order]
        need(len(order)==len(cells) and sorted(order)==list(range(len(cells))),'one_to_one_column_mapping')
        restored=['']*len(cells)
        for i,v in zip(order,changed):restored[i]=v
        need(restored==cells,'all_numeric_tokens_exactly_preserved')
        for target in (old_hash,new_hash):
            for value in (cells if target is old_hash else restored):target.update(struct.pack('>d',float(value)))
        writer.writerow(changed);count+=1
    need(count==30001 and old_hash.digest()==new_hash.digest(),'full_original_binary64_inventory')
    return out.getvalue().encode(),dict(rows=count,scalars=count*len(old_header),original_order_binary64_sha256=old_hash.hexdigest(),
        restored_original_order_binary64_sha256=new_hash.hexdigest(),numeric_tokens_recomputed=False)


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        new_claims_created=False,new_reservations_created=False,new_P8_local_Train_attested=False,
        whole_local_training_reader_attested=False,full_P8_accepted=False)
    try:
        own,p=declaration();need(shutil.disk_usage(D).free>8*GIB+p['maximum_output_bytes'],'derivative_cache_space')
        entry=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
        need(entry.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_context')
        prefix=load('P8_feedback548_qualified526',entry);prefix.reader_context();sys.path.insert(0,str(OWN))
        module=load('P8_feedback548_reader',OWN/'p8_local_feedback_reading.py')
        sealer=load('P8_feedback548_actual_sealer',OWN/'Seal-Server15Attempt.py')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from p8_scientific_dense_reading import read_window
        before_sdk=source_closure(SDK);arguments=dict(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
            maximum_bytes=4*GIB,maximum_files=20000,verify_pointer=D/'Seals'/ATTEMPT/'pointer.archive.json')
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments))
        results=[];faults=[]
        old_core=['tick','time','source']+['path'+str(i) for i in range(1,5)]+['soma'+str(i) for i in range(1,5)]+['lt_input','lt_decision','lt_output','neuron_output']
        new_core=['tick','time','source']+['R01_terminal'+str(i) for i in range(4)]+['R01_soma'+str(i) for i in range(4)]+['R01_lt_input','R01_output','R01_lt_output','R01_lt_potential']
        old_feedback=['tick','time','feedback_origin']+['feedback'+str(i) for i in range(1,5)]
        new_feedback=['tick','time','feedback_origin']+['feedback'+str(i) for i in range(4)]
        for case_id in CASES:
            folder=PRIMARY/'native-gate/native/AxoneAllSpansLocalM4'/case_id;summary=read(folder/'study.json');condition=read(folder/'condition.json')
            need(summary['complete'] is True and summary['classification_evaluated'] is False and condition['frequency_hz']==20000 and
                condition['end_tick']==30000 and condition['M']==4,'actual_closed_P5_M4_window')
            rows={v['path']:v for v in summary['artifacts']};index=summary['index'][4]
            need(index['id']=='train4' and index['phase']=='Train' and all(rows[row['path']]==row for row in
                (index['trace'],index['feedback_trace'],index['evidence'])),'original_bound_window4')
            report=json.loads(payload(folder,rows['training.json.zlib']));metadata=json.loads(payload(folder,index['evidence']))
            need(report['kind']=='axone_local_training_attempt' and report['rules']==[condition['rule']]*4 and
                metadata['purpose']=='LocalPlasticity' and report['journal'][4]['purpose']=='LocalPlasticity','actual_local_rule_phase')
            raw,core_tokens=adapt(payload(folder,index['trace']),old_core,new_core,list(range(12))+[14,13,12])
            feedback,feedback_tokens=adapt(payload(folder,index['feedback_trace']),old_feedback,new_feedback,list(range(7)))
            fixture=OUT/case_id;fixture.mkdir(exist_ok=False)
            reference=dict(samples=30001,dense=framed(fixture,'physical.csv.qcf',raw),feedback=framed(fixture,'feedback.csv.qcf',feedback))
            physical=read_window(fixture,reference,['R01'],condition['expected_source_ticks'])
            teacher=condition['expected_teacher_front_ticks'] if condition['method']=='physical_teacher' else None
            kwargs=dict(mode=condition['method'],teacher_events=teacher,rules=report['rules'],event_journal=report['journal'][4]['local_events'],
                plastic_phase=True,feedback_delay_ticks=40)
            checked=module.read_feedback_window(fixture,reference,['R01'],'R01',**kwargs)
            need(checked['dense_scalars']==p['dense_scalars_per_window'] and checked['feedback_scalars']==p['feedback_scalars_per_window'] and
                checked['local_events']>0,'every_actual_paired_sample_and_edge')
            def rejects(label,operation):
                try:operation()
                except ValueError as error:faults.append(dict(case_id=case_id,field=label,rejected=True,reason=str(error)))
                else:raise ValueError('P8_feedback548_real_fault_accepted_'+label)
            changed=copy.deepcopy(kwargs);changed['event_journal'][0]['delay_increment_s']+=1.
            rejects('invented_local_increment',lambda:module.read_feedback_window(fixture,reference,['R01'],'R01',**changed))
            changed=copy.deepcopy(kwargs);changed['event_journal']=changed['event_journal'][:-1]
            rejects('omitted_actual_local_edge',lambda:module.read_feedback_window(fixture,reference,['R01'],'R01',**changed))
            for label,column in [('invented_feedback_origin',2),('different_feedback_clock',1)]:
                lines=feedback.decode().splitlines();cells=lines[1].split(',');cells[column]='1' if column==2 else '0.00005';lines[1]=','.join(cells)
                altered=copy.deepcopy(reference);altered['feedback']=framed(fixture,label+'.csv.qcf',('\n'.join(lines)+'\n').encode())
                rejects(label,lambda altered=altered:module.read_feedback_window(fixture,altered,['R01'],'R01',**kwargs))
            results.append(dict(case_id=case_id,plasticity_enabled=condition['plasticity_enabled'],source_study=ref(folder/'study.json'),
                source_physical=index['trace'],source_feedback=index['feedback_trace'],source_evidence=index['evidence'],
                fixture_only=True,actual_P8_local_Train=False,core_tokens=core_tokens,feedback_tokens=feedback_tokens,
                physical_source_events=physical['source_events'],reading=checked))
        need(len(results)==4 and len(faults)==16,'four_actual_windows_and_sixteen_faults')
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments))
        need(source_closure(SDK)==before_sdk,'frozen_SDK_unchanged')
        need(sum(v.stat().st_size for v in OUT.rglob('*') if v.is_file())<=p['maximum_output_bytes'],'whole_derivative_cache_budget')
        save(OUT/'actual-feedback-checks.json',dict(complete=True,positive_windows=results,negative_controls=faults,
            actual_checks=20,actual_source_P5_primary_unchanged=True,SDK_unchanged=True,
            new_P8_local_Train_attested=False,whole_local_training_reader_attested=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],actual_checks=20,
            positive_windows=4,actual_fault_controls=16,actual_samples=120004,paired_scalars=2640088,
            every_original_numeric_token_and_binary64_value_preserved=True,feedback_reader_qualified_on_R1_P5_format_fixtures=True,
            checks=ref(OUT/'actual-feedback-checks.json'))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_retained_window_qualification');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_feedback548_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=3600) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
