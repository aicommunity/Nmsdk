"""Bind physical reconstruction to the real, closed interrupted P4 records.

No training claim is released or acquired. The fresh output has its own disk
ticket; the negative original Native remains negative. Models run only in C++.
"""
from __future__ import annotations
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
from types import SimpleNamespace

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
OUTPUT=BASE+'P4/physical-recovery-v1/'
PROTOCOL=BASE+'protocols/P4-main-physical-recovery-v1.json'
ARCHIVE='7d37d9df-beda-4bdd-9cc2-7068e364f154'
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
READBACK='Experiments/archive-copy-p4-interrupted-training-176-01'
POINTER='Seals/p4-readback-176-01/pointer.archive.json'
READBACK_SHA='cdaf4cdf35399d15de896e1cfb0b457bda2f6b8cbf62a22f99942680fb8fd966'
PARENT='3aa9e3c8ebc56b260fca210c4076527e9ba30e98'
PREFIX='P4PhysicalRecovery/AxoneMainPhysicalRecovery.ReconstructsObservedPhysicsWithoutTraining/'
IDS=tuple('axone_span25_'+tail for tail in (
    'c1000pf_ns_canonical_b128','c1000pf_ns_canonical_b2048','c1000pf_ns_canonical_b512','c1000pf_rs_canonical_b128',
    'c25pf_ns_canonical_b128','c25pf_ns_canonical_b2048','c25pf_ns_canonical_b512',
    'c25pf_rs_canonical_b128','c25pf_rs_canonical_b2048','c25pf_rs_canonical_b512'))
FILES=[SCRIPTS+n for n in ('main_physical_recovery.py','test_main_physical_recovery.py',
    'Prepare-Server15P4PhysicalRecovery.py','Run-Server15NativeGate.py','Seal-Server15Attempt.py',
    'native_input_bundle.py','main_capacity.py','main_execution_budget.py')]
FILES+=['Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
    'Tests/Integration/Support/AxoneMainPhysicalRecovery.inc','Tests/Integration/Support/AxoneMainTrainingPlan.h',
    'Tests/Integration/Support/AxoneTrainingLineage.h','Tests/Integration/Support/AxoneStudyArtifacts.h',
    'Tests/Integration/Libraries/CMakeLists.txt','Docs/StructTrain/AxoneTimeLearner/P4PhysicalRecoveryProtocol.ru.md']
PULSE='Libraries/Nmsdk-PulseLib/Core/'
FILES+=[PULSE+'TimeLearner/'+n for n in ('AxoneNativeModelBuilder.cpp','AxoneNativeModelBuilder.h','ModelArchive.cpp',
    'ModelArchive.h','AxoneNetworkArchive.h','AxoneArchiveLineage.h','ModelIdentity.cpp','ModelIdentity.h','AxoneNativeProbe.cpp','AxoneNativeProbe.h')]
FILES+=[PULSE+n for n in ('NAxoneTreeChain.cpp','NAxoneTreeChain.h','NNeuronAxoneTimeLearner.cpp','NNeuronAxoneTimeLearner.h')]

def need(value,reason):
    if not value:raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    p=Path(p);b=p.read_bytes();return dict(path=p.as_posix(),bytes=len(b),sha256=sha(b))
def source_record(root,name):
    b=(root/name).read_bytes().replace(b'\r\n',b'\n');return dict(workspace_path=name,canonical_lf_bytes=len(b),canonical_lf_sha256=sha(b))
def load_seal(source):
    p=source/SCRIPTS/'Seal-Server15Attempt.py';s=importlib.util.spec_from_file_location('physical_recovery_seal',p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def validate_case(row):
    need(row['case_id'] in IDS and row['missing_final_archive'] is True and
        row['original_failure']=='invalid_axone_lineage: source_input_fingerprint_sha256','recovery_exact_original_scope')
    small='_c25pf_' in row['case_id'];need(row['training_state']==('Exact' if small else 'InvalidObservation') and
        row['observed_exact'] is small and row['saved_windows']==(14 if small else 1),'recovery_original_outcome')
    need(len(row['final_parameters'])==4 and all(p['synapses']==1 and p['resistance']==86e6 for p in row['final_parameters'])
        and [p['delay_ticks']for p in row['final_parameters']]==([540,455,293,40]if small else [40]*4),
        'recovery_only_observed_delay_edits')
    need(len(row['training_report_raw_sha256'])==64 and len(row['source_input_fingerprint_sha256'])==64,'recovery_hash_shape')

def parents(source,data,verify=True):
    need(data.resolve()==DATA and socket.gethostname().upper()=='AQUA3060','recovery_server15')
    seal=load_seal(source);seal.root_identity(data,ARCHIVE)
    if verify:
        with redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=data,archive_id=ARCHIVE,
            verify_pointer=data/POINTER,maximum_bytes=2*1024**3,maximum_files=20000))
    pointer=read(data/POINTER);raw=(data/READBACK/'result.json').read_bytes();receipt=json.loads(raw)
    need(pointer['attempt_relative']==READBACK and pointer['status']['analysis_complete'] is True and sha(raw)==READBACK_SHA,
        'recovery_accepted_readback_changed')
    need(receipt['analysis_complete'] is True and receipt['root_commit']==PARENT and receipt['models_executed'] is False
        and receipt['new_training'] is False and receipt['original_native_failure_accepted'] is False
        and receipt['missing_final_archive_reconstructed'] is False and receipt['total_saved_windows']==88
        and tuple(r['case_id']for r in receipt['cases'])==IDS,'recovery_complete_original_readback')
    for row in receipt['cases']:validate_case(row)
    return pointer,receipt

def condition(source,data,pointer,row):
    validate_case(row);case_id=row['case_id'];index=read(source/BASE/'P4/main-axone-training-index.json')
    original=index['configurations'][case_id];config=read(source/original['workspace_path'])
    need(source_record(source,original['workspace_path'])==original,'recovery_original_config_lf')
    identities=data/READBACK/case_id/'observed-physical-identities.json'
    actual=record(identities);need({k:actual[k]for k in ('bytes','sha256')}==
        {k:row['final_identities'][k]for k in ('bytes','sha256')},'recovery_sealed_identities_changed')
    original_pointer=read(Path(row['native_pointer']['path']));gate=data/original_pointer['attempt_relative']
    need(record(row['native_pointer']['path'])['sha256']==row['native_pointer']['sha256'] and
        original_pointer['manifest']['sha256']==row['native_manifest_sha256'] and
        original_pointer['status']['native_checks_passed'] is False and
        original_pointer['status']['process_closure']=='bound_windows_job_closed','recovery_original_native_must_stay_failed')
    folder=gate/'native-gate/native/AxoneMainTraining'/case_id;study=read(folder/'study.json')
    need(record(folder/'study.json')['sha256']==row['study']['sha256'],'recovery_original_study')
    def artifact(name):
        found=[a for a in study['artifacts']if a['path'] in (name,name+'.zlib')];need(len(found)==1,'recovery_missing_original:'+name)
        a=found[0];r=record(folder/a['path']);need(r['bytes']==a['stored_bytes'] and r['sha256']==a['stored_sha256'],'recovery_original_artifact')
        return dict(r,encoding=a['encoding'],raw_bytes=a['raw_bytes'],raw_sha256=a['raw_sha256'])
    report=artifact('training.json');need(report['raw_sha256']==row['training_report_raw_sha256'],'recovery_original_report_hash')
    claim=Path(row['primary_claim']['path']);need(record(claim)['sha256']==row['primary_claim']['sha256'],'recovery_primary_claim_changed')
    receiver=record(data/config['receiver_reference']['archive_relative'])
    need(receiver['sha256']==config['receiver_reference']['archive_sha256'],'recovery_receiver_archive_changed')
    return dict(kind='axone_main_physical_recovery_condition',schema_version=1,id=case_id,runtime_execution_allowed=True,
        new_training_allowed=False,original_configuration=original,original_training_root=PARENT,
        original_native_pointer=row['native_pointer'],original_native_manifest_sha256=row['native_manifest_sha256'],
        original_training_state=row['training_state'],original_presentations=row['saved_windows'],
        training_report_sha256=row['training_report_raw_sha256'],readback_archive_manifest_sha256=pointer['manifest']['sha256'],
        observed_identities=actual,original_initial_model=artifact('initial-model.json'),original_training_report=report,
        receiver_archive=receiver,primary_claim=record(claim),source_input_fingerprint_sha256=row['source_input_fingerprint_sha256'],
        source_dataset_origin='fresh_declared_initial_target',training_attestation_transferred=False)

def limits():return dict(maximum_wall_seconds=1800,maximum_memory_bytes=2*1024**3,maximum_primary_bytes=512*1024**2,
    maximum_log_bytes=64*1024**2,minimum_free_bytes=64*1024**3,guard_poll_seconds=1.)

def input_rows(data,conditions):
    externals={}
    for p in (data/'archive.root.json',data/POINTER,data/READBACK/'result.json'):
        externals[str(p)]=record(p)
    for c in conditions:
        for key in ('observed_identities','original_initial_model','original_training_report','receiver_archive','primary_claim'):
            p=Path(c[key]['path']);externals[str(p)]=record(p)
    return [dict(name='recovery_input_'+str(i),**r)for i,r in enumerate(externals.values())]

def generate(source,output,inputs_output,data=DATA):
    source=source.resolve();pointer,receipt=parents(source,data);conditions=[];names=set(FILES)
    for row in receipt['cases']:
        c=condition(source,data,pointer,row);name=OUTPUT+c['id']+'.json';conditions.append((name,c))
        original=c['original_configuration'];names.add(original['workspace_path']);cfg=read(source/original['workspace_path'])
        names.add(cfg['source_condition_record']['workspace_path']);names.add(cfg['corpus_record']['workspace_path'])
    records=[source_record(source,n)for n in sorted(names)]
    from . import native_input_bundle as bundle
    rows=input_rows(data,[c for _,c in conditions]);inputs_output=inputs_output.resolve()
    need(inputs_output.parent==data/'Experiments' and not inputs_output.exists(),'recovery_fresh_input_bundles')
    inputs_output.mkdir();bundles=[]
    for i,start in enumerate(range(0,len(rows),bundle.MAXIMUM_MEMBERS)):
        b=bundle.create(rows[start:start+bundle.MAXIMUM_MEMBERS],inputs_output/('inputs'+str(i)+'.bundle.json'))
        b['name']='physical_recovery_bundle_'+str(i);bundles.append(b)
    from .main_capacity import record as capacity_record
    registry=Path(r'C:\Projects\nmsdk-axone-control\main-capacity-v1')
    recipe=dict(kind='axone_main_physical_recovery_contract',schema_version=1,protocol_id='P4-main-physical-recovery-v1',
        runtime_execution_allowed=True,expected_test_ids=[PREFIX+i for i in IDS],source_records=records,
        conditions=[],data_root=str(data),archive_id=ARCHIVE,execution_limits=limits(),capacity_case_id='p4_physical_recovery',
        capacity_policy=dict(registry_directory=str(registry),capability_record=capacity_record(registry/'capability.json')),
        external_data_inputs=bundles,
        scope='Cold physical reconstruction/export/import only; no Train, Cal, Test or dynamic checkpoint.',scientific_verdict=None)
    def save(name,c):
        p=output/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('x',encoding='utf-8',newline='\n')as f:json.dump(c,f,indent=2,allow_nan=False);f.write('\n')
        return source_record(output,name)
    for name,c in conditions:recipe['conditions'].append(save(name,c))
    recipe['source_records']+=recipe['conditions'];save(PROTOCOL,recipe)
    return recipe

def admit(recipe,args,data,marker,source):
    from .main_capacity import DiskCapacity,record as capacity_record
    from ..TimeLearner.native_gate_inputs import valid_windows_declarations
    need(recipe['kind']=='axone_main_physical_recovery_contract' and recipe['protocol_id']=='P4-main-physical-recovery-v1'
        and recipe['expected_test_ids']==[PREFIX+i for i in IDS] and args.case_id is None and args.main_condition is None,
        'recovery_exact_ten_case_gate')
    need(recipe['execution_limits']==limits() and args.memory_bytes==limits()['maximum_memory_bytes']
        and args.wall_seconds==limits()['maximum_wall_seconds'],'recovery_declared_resources')
    pointer,receipt=parents(source,data)
    need(len(recipe['conditions'])==10,'recovery_condition_inventory')
    checked=[]
    for record_,row in zip(recipe['conditions'],receipt['cases']):
        expected=condition(source,data,pointer,row);checked.append(expected)
        need(record_['workspace_path']==OUTPUT+row['case_id']+'.json' and source_record(source,record_['workspace_path'])==record_
            and read(source/record_['workspace_path'])==expected,'recovery_bound_condition_changed')
    from . import native_input_bundle as bundle
    rows=input_rows(data,checked);chunks=[rows[i:i+bundle.MAXIMUM_MEMBERS]for i in range(0,len(rows),bundle.MAXIMUM_MEMBERS)]
    need(len(chunks)==len(recipe['external_data_inputs']),'recovery_bundle_inventory')
    for declaration,members in zip(recipe['external_data_inputs'],chunks):
        path=Path(declaration['path']).resolve(strict=True)
        need(path.is_relative_to(data/'Experiments') and record(path)['sha256']==declaration['sha256']
            and path.stat().st_size==declaration['bytes'],'recovery_input_bundle_changed')
        bundle.verify(path,expected_rows=members)
    ticket=Path(args.study_capacity_reservation).resolve(strict=True)
    need(ticket.is_relative_to(data/'Reservations/MainDisk') and not ticket.is_symlink() and not ticket.is_junction(),'recovery_quantity_ticket')
    policy=recipe['capacity_policy'];registry=Path(policy['registry_directory'])
    need(registry==Path(r'C:\Projects\nmsdk-axone-control\main-capacity-v1') and
        capacity_record(registry/'capability.json')==policy['capability_record'],'recovery_capacity_policy')
    pool=DiskCapacity(registry);admission=pool.admit(ticket,case_id=recipe['capacity_case_id'],root_commit=args.expected_root_commit,
        storage_id=args.archive_id,minimum_bytes=limits()['maximum_primary_bytes']+1024**3)
    need(pool.capability['volume_serial']==marker['volume_serial'],'recovery_capacity_volume')
    inputs=list(recipe['external_data_inputs'])+[dict(name='recovery_capacity_ticket',path=str(ticket),**capacity_record(ticket))]
    need(valid_windows_declarations(inputs) and all(Path(r['path']).resolve(strict=True).is_relative_to(data)for r in inputs),
        'recovery_native_external_inputs')
    return dict(limits=limits(),capacity_admission=admission,external_data_inputs=inputs)

if __name__=='__main__':
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
    from Scripts.StructTrain.AxoneTimeLearner.main_physical_recovery import generate as generate_bound
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--inputs-output',type=Path,required=True)
    a=p.parse_args();generate_bound(a.source_root,a.output,a.inputs_output)
