"""Seal/account the actual peer window and compare it with retained525/526.

No Native, models, Train/Cal/Test replay, compiler or new physical claim.
Negative numerical differences are retained as results, never hidden by epsilon.
"""
import ast
import copy
from contextlib import redirect_stdout
import csv
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import traceback
from types import SimpleNamespace

sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
OWN=C/'p8-peer586-source-01'
OUT=D/'Reviews/p8-minipc-numerical586-reading-01'
JOB=C/'p8-peer586-job-01'
ATTEMPT='p8-peer-numeric584-n8-span25-r01-01'
PRIMARY=D/'NativeChecks'/ATTEMPT
PREFIX=D/'Reviews/p8-Evaluation526-window0-01'
MIB,GIB=1024**2,1024**3
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
FP='cb47f8bd8284d0caa4bdee910d8376e772e2faf8ed5ce9516aad489bd052c439'


def load(name,path):
    import importlib.util
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


helper=load('P8_minipc_reading586_helpers515',C/'p8-longwall515-source-01/qualify-long-wall515.py')
read,record,ref,blob,natural=helper.read,helper.record,helper.ref,helper.blob,helper.natural


def need(condition,reason):
    if not condition:raise ValueError('P8_minipc_reading586_'+reason)


def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();need(len(raw)<=MIB and Path(path).parent==OUT,'own_bounded_metadata')
    with Path(path).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    return ref(path)


def declaration():
    helper.declaration();need(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_only')
    own,p=read(OWN/'source.json'),read(OWN/'protocol.json')
    need(own['kind']=='axone_P8_peer586_source' and len(own['files'])==6,'source_descriptor')
    for row in own['files']:
        path=OWN/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
            path.read_bytes()==blob(own['root_commit'],row['workspace_path']),'source_bytes')
        if path.suffix=='.py':ast.parse(path.read_bytes())
    need(Path(__file__).read_bytes()==(OWN/Path(__file__).name).read_bytes(),'actual_entry')
    pair=subprocess.run([str(helper.GIT),'-C',str(helper.CACHE),'rev-parse',own['root_commit']+':Bin'],capture_output=True,timeout=60,creationflags=0x08000000)
    need(pair.returncode==0 and pair.stdout.decode().strip()==own['bin_commit'],'source_gitlink')
    need((OWN/'protocol.json').read_bytes()==blob(own['bin_commit'],own['policy_workspace_path'],helper.CACHE/'Bin') and p==dict(
        kind='axone_P8_minipc_numerical586_independent_reading',schema_version=1,node='AQUA3060',execution_node='MINIPC',
        actual_parent_attempt=ATTEMPT,control_runtime_fingerprint=FP,windows=1,samples=30001,dense_scalars=450015,
        comparison='all_dense_and_native_and_physical_binary64_bits',epsilon_used_for_cross_host_equivalence=False,
        Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,
        Train_or_Cal_or_Test_replay_allowed=False,threshold_selection_allowed=False,full_P8_accepted=False,
        maximum_archive_bytes=GIB,maximum_archive_files=10000,limits=dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=7200)),
        'published_scope')
    sys.path.insert(0,str(SDK));contract=load('P8_minipc_reading586_archive',OWN/'p8_minipc_numerical_archive.py')
    sealer=load('P8_minipc_reading586_sealer',OWN/'Seal-Server15Attempt.py');return own,p,contract,sealer


def original_context():
    path=C/'p8-reading526-source-01/read-first-evaluation-window526.py'
    need(path.read_bytes()==blob('921f02ef08c6aa6e7721d0f2a74792eb8f70839b',
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-reading526/read-first-evaluation-window526.py'),'qualified526_entry')
    prefix=load('P8_minipc_reading586_qualified526',path);_,_,parent,context=prefix.declaration()
    _,_,current,runtime,policy,retained,binding,lifecycle,limits,request=context
    condition,provenance,_,_,_=parent.frozen_inputs(current,runtime,policy,retained,binding,lifecycle,request)
    def exact_input(key):
        row=condition['input_records'][key];path=retained.OLD_INPUTS/row['workspace_path']
        need(record(path)=={k:row[k] for k in ('bytes','sha256')},'original_shared_historical_input');return path.read_bytes()
    source=request.strict(exact_input('evaluation'));request.evaluation.validate(source,exact_input('panel'),exact_input('corpus'))
    need(record(PREFIX/'verification.json')==dict(bytes=735,sha256='2e79068f86c98c84aa4ec08ffc75ab06c8913ad2128f47e225acc5ac442cb8b1') and
        read(PREFIX/'verification.json')['complete'] is True and natural(read(PREFIX/'owner.json')) and
        record(PREFIX/'actual-window-reading.json')==dict(bytes=4256,sha256='aecb2c0138ad47057c48342be97eb21295e5eea748cd4340fc801cfe45a1ff24'),
        'independently_accepted_retained_baseline')
    saved=read(PREFIX/'actual-window-reading.json');need(record(saved['closed_window']['path'])==
        {k:saved['closed_window'][k] for k in ('bytes','sha256')},'closed_original_window_unchanged')
    return prefix,prefix.reader_context(),source,saved,provenance


def full_bits(value):
    """Typed full JSON digest; every float contributes its exact IEEE754 bits."""
    sha=hashlib.sha256();counts=dict(floats=0,integers=0,strings=0,containers=0)
    def visit(v):
        if v is None:sha.update(b'n')
        elif type(v) is bool:sha.update(b't' if v else b'f')
        elif type(v) is int:
            raw=str(v).encode();sha.update(b'i'+str(len(raw)).encode()+b':'+raw);counts['integers']+=1
        elif type(v) is float:
            need(math.isfinite(v),'finite_full_packet_number');sha.update(b'd'+struct.pack('>d',v));counts['floats']+=1
        elif type(v) is str:
            raw=v.encode();sha.update(b's'+str(len(raw)).encode()+b':'+raw);counts['strings']+=1
        elif type(v) is list:
            sha.update(b'[');counts['containers']+=1
            for item in v:visit(item)
            sha.update(b']')
        elif type(v) is dict:
            sha.update(b'{');counts['containers']+=1
            for key in sorted(v):need(type(key) is str,'JSON_object_key');visit(key);visit(v[key])
            sha.update(b'}')
        else:raise ValueError('P8_minipc_reading586_non_JSON_packet')
    visit(value);return dict(sha256=sha.hexdigest(),**counts)


def packet_differences(a,b,path='$',output=None):
    if output is None:output=[]
    if len(output)>=32:return output
    if type(a) is not type(b):output.append(dict(path=path,reason='JSON_type',original=type(a).__name__,peer=type(b).__name__))
    elif type(a) is dict:
        if set(a)!=set(b):output.append(dict(path=path,reason='object_keys',original=sorted(a),peer=sorted(b)))
        for key in sorted(set(a)&set(b)):packet_differences(a[key],b[key],path+'.'+key,output)
    elif type(a) is list:
        if len(a)!=len(b):output.append(dict(path=path,reason='array_length',original=len(a),peer=len(b)))
        for n,(x,y) in enumerate(zip(a,b)):
            packet_differences(x,y,path+'['+str(n)+']',output)
            if len(output)>=32:break
    elif type(a) is float:
        if struct.pack('>d',a)!=struct.pack('>d',b):output.append(dict(path=path,reason='binary64_bits',original=struct.pack('>d',a).hex(),peer=struct.pack('>d',b).hex()))
    elif a!=b:output.append(dict(path=path,reason='value',original=str(a)[:128],peer=str(b)[:128]))
    return output


def compare_dense(original_root,original,peer_root,peer):
    from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
    readers=[FramedArtifactReader(Path(root)/value['path'],value) for root,value in ((original_root,original),(peer_root,peer))]
    streams=[csv.reader(r.lines()) for r in readers];headers=[next(v,None) for v in streams]
    need(headers[0]==headers[1] and type(headers[0]) is list and len(headers[0])==15,'same_complete_dense_columns')
    hashes=[hashlib.sha256(),hashlib.sha256()];mismatches=0;first=[];rows=0;sentinel=object()
    for n,(a,b) in enumerate(itertools.zip_longest(*streams,fillvalue=sentinel)):
        need(a is not sentinel and b is not sentinel and len(a)==len(b)==15 and n<30001,'same_full_dense_shape')
        for column,(x,y) in enumerate(zip(a,b)):
            values=(float(x),float(y));need(all(math.isfinite(v) for v in values),'finite_paired_dense_values')
            bits=[struct.pack('>d',v) for v in values]
            for sha,raw in zip(hashes,bits):sha.update(raw)
            if bits[0]!=bits[1]:
                mismatches+=1
                if len(first)<32:first.append(dict(tick=n,column=headers[0][column],original=bits[0].hex(),peer=bits[1].hex()))
        rows+=1
    need(rows==30001,'all_declared_dense_rows');checks=[v.verification() for v in readers]
    return dict(complete=True,rows=rows,scalars=rows*15,differing_scalars=mismatches,first_differences=first,
        original_binary64_sha256=hashes[0].hexdigest(),peer_binary64_sha256=hashes[1].hexdigest(),
        every_binary64_bit_compared=True,epsilon_used=False,framed_verification=checks)


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,compiler_executed=False,
        Train_or_Cal_or_Test_replayed=False,new_claims_created=False,threshold_selected=False,
        numerical_equivalence_for_one_window=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,p,contract,sealer=declaration();contract.terminal(PRIMARY)
        legacy=sealer.terminal(D/'NativeChecks/p8-peer-numeric537-n14-span25-r01-01','native')
        need(legacy['complete'] is True and legacy['execution_node']=='RYZEN7-5825U','retained_legacy_archive_contract_regression')
        state['legacy_archive_contract_regression_passed']=True
        context=PRIMARY/'execution-context';source=read(context/'source.json')
        for row in source['files']:
            need((context/row['name']).read_bytes()==blob(contract.SOURCE584,row['workspace_path']),'every_actual_peer_source_Git_blob')
        need((context/'protocol.json').read_bytes()==blob(contract.BIN584,source['policy_workspace_path'],helper.CACHE/'Bin'),'actual_peer_protocol_Git_blob')
        transported=read(PRIMARY/'peer-transport585.json');pub=PRIMARY/'publication585'
        need(read(pub/'user-owned-Git-bootstrap.json')['complete'] is True,'actual_User_owned_publication_receiver')
        evidence=C/'p8-peer586-evidence585-source-01';publication_source=read(evidence/'source.json')
        need(publication_source['kind']=='axone_P8_peer585_source' and publication_source['root_commit']==contract.SOURCE585 and
            publication_source['bin_commit']==contract.BIN585 and len(publication_source['files'])==4,'exact_publication_source_descriptor')
        archived=pub/'execution-context';archived.mkdir(exist_ok=False)
        for row in publication_source['files']:
            path=evidence/row['name'];need(record(path)=={k:row[k] for k in ('bytes','sha256')} and
                path.read_bytes()==blob(contract.SOURCE585,row['workspace_path']),'every_publication_source_Git_blob')
        need((evidence/'protocol.json').read_bytes()==blob(contract.BIN585,publication_source['policy_workspace_path'],helper.CACHE/'Bin'),
            'actual_publication_protocol_Git_blob')
        for name in [r['name'] for r in publication_source['files']]+['source.json','protocol.json','source-packet-verification.json']:
            raw=(evidence/name).read_bytes();need(len(raw)<=MIB,'small_source_context')
            with (archived/name).open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            need(record(archived/name)==record(evidence/name),'archived_publication_source_bytes')
        config=read(context/'configuration.json');first=read(PRIMARY/'first-native-claim.json')
        central_claim=Path(config['first_claim']);need(record(central_claim)==record(PRIMARY/'first-native-claim.json'),'same_central_permanent_claim')
        for row in config['original_inputs']:need(record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_actual_original_inputs')
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,runtime_content_identity,digest_json
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        baseline_runtime=read(config['control_runtime_manifest']['path']);verify_runtime(baseline_runtime)
        manifest=read(PRIMARY/'runtime.json')
        need(record(config['control_runtime_manifest']['path'])=={k:config['control_runtime_manifest'][k] for k in ('bytes','sha256')} and
            runtime_content_identity(manifest)==runtime_content_identity(baseline_runtime)==manifest['runtime_identity'] and
            digest_json(manifest['runtime_identity'])==FP and source_closure(SDK)==manifest['source_closure'],'same_accepted_control_code_and_clean_SDK')
        need(audit_junit(PRIMARY/'native-gate/native.xml',[contract.ID],full_names=True)==read(PRIMARY/'result.json')['gate']['inventory'],
            'one_actual_passing_JUnit')
        ticket=first['capacity_admission']['ticket'];pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1')
        ticket_path=D/'Reservations/MainDisk'/(ATTEMPT+'.json')
        need(read(ticket_path)==ticket and record(ticket_path)==first['capacity_admission']['ticket_record'],'same_reserved583_quantity')
        pool.admit(ticket_path,case_id=config['case_id'],root_commit=config['source_commit'],storage_id=ARCHIVE,minimum_bytes=GIB)
        arguments=dict(data_root=D,archive_id=ARCHIVE,maximum_bytes=p['maximum_archive_bytes'],maximum_files=p['maximum_archive_files'])
        pointer_path=D/'Seals'/ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            if not pointer_path.exists():sealer.seal(SimpleNamespace(**arguments,attempt=PRIMARY,role='native',seal_id=ATTEMPT))
            sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        pointer=read(pointer_path);state['pointer']=ref(pointer_path)
        settlement=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'closed_quantity_inside_reservation')
        save(OUT/'quantity-settlement.json',dict(complete=True,ticket=ref(ticket_path),pointer=ref(pointer_path),settlement=settlement));state['quantity_settled']=True
        prefix,module,source,saved,provenance=original_context()
        root=PRIMARY/'native-gate/native/P8PeerNumericalControl';store=PRIMARY/'native-gate/native/P8PeerNumericalControlStore'
        study=module.Study(root);summary=study.summary
        need(summary['kind']=='axone_p8_single_window_peer_numerical_control' and summary['complete'] is True and
            summary['captured_windows']==1 and summary['samples']==30001 and summary['dense_scalars']==450015 and
            summary['frequency_hz']==20000 and summary['full_packet_requests']==3 and summary['full_packet_windows']==266 and
            summary['full_packet_consumed'] is summary['Train_executed'] is summary['Cal_executed'] is summary['threshold_selected'] is
            summary['independent_Test_program_completed'] is summary['numerical_equivalence_attested'] is summary['scientific_P8_complete'] is False,
            'exact_single_window_control_not_full_Test')
        freeze=read(config['original_inputs'][1]['path'])
        need(study.json('input-freeze.json')==freeze and study.json('input-export-manifest.json')==read(config['original_inputs'][0]['path']),
            'actual_native_used_original_export_and_freeze')
        entry=study.json('IndependentTest_0.json');stream=module.EvaluationStream(source,freeze);reading=stream.consume(root,store,entry)
        need(reading['samples']==30001 and reading['scalars']==450015 and stream.count==1,'full_control_dense_native_physics_read')
        phase=study.json('phase0-control-report.json')
        need(phase['complete'] is phase['finished'] is False and phase['state']=='Ready' and len(phase['journal'])==1,
            'expected_incomplete_whole_Test_control_boundary')
        report=study.json('observation-store.json')
        need(report['kind']=='axone_arbor_observation_store' and report['stored_windows']==1 and report['faulted'] is False and
            Path(report['root'])==Path(transported['origin'])/'native-gate/native/P8PeerNumericalControlStore',
            'one_original_peer_store_with_explicit_relocation')
        original_entry=prefix.closed_json(saved['closed_window']['path']);original_root=Path(saved['closed_window']['path']).parent
        original_store=original_root.parent/'P8ScientificEvaluationStore'
        dense=compare_dense(original_root,original_entry['traces']['dense'],root,entry['traces']['dense'])
        from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values
        original_packet=values(original_store,original_entry['window_reference']);peer_packet=values(store,entry['window_reference'])
        original_bits,peer_bits=full_bits(original_packet),full_bits(peer_packet)
        differences=packet_differences(original_packet,peer_packet)
        changed=copy.deepcopy(peer_packet);frame=changed[1]['native']['samples'][0];old=float(frame['lt_potential'])
        frame['lt_potential']=math.nextafter(old,math.inf)
        need(math.isfinite(frame['lt_potential']) and full_bits(changed)['sha256']!=peer_bits['sha256'],
            'actual_native_one_ULP_fault_must_be_detected_without_epsilon')
        equivalence=dense['differing_scalars']==0 and original_bits==peer_bits and not differences
        byte_audit=study.remaining_bytes()
        save(OUT/'numerical-comparison.json',dict(complete=True,dense=dense,actual_peer_window_reading=reading,
            original_accepted526_window_reading=saved['reading'],native_and_full_physical_original=original_bits,
            native_and_full_physical_peer=peer_bits,first_packet_differences=differences,
            actual_native_one_ULP_fault_detected=True,study_byte_inventory=byte_audit,
            numerical_equivalence_for_one_window=equivalence,scope='span25_R01_M4_20kHz_first_target_only',
            phase0_whole_Test_intentionally_incomplete=True,potentials_in_arbitrary_model_units=True,
            valid_numerical_differences_preserved=True,Train_or_Cal_or_Test_replayed=False,scientific_dispatch_admitted=False,full_P8_accepted=False))
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**arguments,verify_pointer=pointer_path))
        need(record(saved['closed_window']['path'])=={k:saved['closed_window'][k] for k in ('bytes','sha256')} and
            source_closure(SDK)==manifest['source_closure'],'unchanged_original_baseline_and_SDK_after_comparison')
        verify_runtime(baseline_runtime)
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            numerical_equivalence_for_one_window=equivalence,dense_scalars_compared=450015,
            all_native_frames_and_frozen_physical_images_compared=True,numerical_comparison=ref(OUT/'numerical-comparison.json'),
            original_baseline_recalculated=False,remaining_P8_conditions_still_require_their_own_admissions=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state);return 0 if state['complete'] else 1


def main():
    if sys.argv[1:]==['--worker']:return worker()
    need(not sys.argv[1:],'explicit_one_window_independent_reading');OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    api=load('P8_minipc_reading586_bounded_query',OWN/'bounded_windows_job_membership.py');observations=[]
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
        memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=7200) as job:
        api.install(job,observations);closed=job.wait()
    save(OUT/'outer-membership-query.json',dict(instance_only=True,observations=observations,native_backend_modified=False))
    save(OUT/'owner.json',closed);return 0 if natural(closed) else 1


if __name__=='__main__':raise SystemExit(main())
