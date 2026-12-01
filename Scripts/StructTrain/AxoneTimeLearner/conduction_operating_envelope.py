"""Declare remaining P1 conditions; configurations contain no experimental data."""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import struct

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
DIRECTORY=BASE+'P1/operating-envelope-v1/'
PROTOCOL=BASE+'protocols/P1-operating-envelope-v1.json'
ADMISSION=BASE+'protocols/P1-operating-envelope-admission-v1.json'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
SPANS=(25,50,100,200,480);FREQUENCIES=(2000,20000,40000)
DELAYS=(.001,.002,.01,.02,.05,.1,.25,.5)
PREFIX='P1OperatingEnvelope/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/'
OWN=[SCRIPTS+n for n in ('conduction_operating_envelope.py','test_conduction_operating_envelope.py','Prepare-Server15ConductionEnvelopeSource.py',
    'Run-Server15NativeGate.py','Seal-Server15Attempt.py')]+[
    'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp',
    'Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
    'Tests/Integration/Support/ConsoleLikeInit.h','Tests/Integration/Libraries/CMakeLists.txt',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneDelay.cpp','Libraries/Nmsdk-PulseLib/Core/NAxoneDelay.h',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneChain.cpp','Libraries/Nmsdk-PulseLib/Core/NAxoneChainAndDelay.cpp',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneChain.h','Libraries/Nmsdk-PulseLib/Core/NAxoneChainAndDelay.h',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneSegment.h','Libraries/Nmsdk-PulseLib/Core/NAxoneCommon.h',
    'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.cpp','Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.cpp',
    'Libraries/Nmsdk-PulseLib/Core/NDatasetBase.cpp','Libraries/Nmsdk-PulseLib/Core/NDatasetBase.h',
    'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.h','Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/StrictNativeJson.h','Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.h',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneSegment.cpp','Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneConductionObservation.cpp',
    'Docs/StructTrain/AxoneTimeLearner/ConductionOperatingEnvelopeProtocol.ru.md',BASE+'P1/recovery-alternative-profile-v1.json']
OWN += [SCRIPTS+n for n in ('conduction_runtime.py','conduction_primary_claim.py','conduction_group_admission.py',
    'test_conduction_runtime.py','Prepare-Server15ConductionRuntimeSource.py','main_evaluation_lineage.py',
    'main_execution_budget.py','native_group_control_source.py','test_main_group_admission.py',
    'main_training_claim.py','native_input_bundle.py','Analyze-Server15NativeGroupControl.py',
    'Analyze-Server15LocalFeedbackM4Control.py','Analyze-Server15CanonicalStudy.py',
    'native_group_admission.py','native_group_control_gate.py','windows_group_reservation.py',
    'windows_group_coordinator.py','windows_owned_worker.py','main_group_admission.py','main_capacity.py')]
OWN += ['Scripts/StructTrain/TimeLearner/'+n for n in ('windows_process.py','native_gate.py','runtime.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/ConductionRuntimeProtocol.ru.md']
OWN += [SCRIPTS+n for n in ('conduction_execution.py','run_conduction_case.py','run_conduction_native_group.py',
    'conduction_envelope_audit.py','Analyze-Server15ConductionEnvelope.py','test_conduction_native_groups.py',
    'Prepare-Server15ConductionGroupsSource.py','Analyze-Server15Conduction.py','Analyze-Server15Factory.py',
    'Analyze-Server15RecoveryFollowup.py')]
OWN += ['Scripts/StructTrain/TimeLearner/model_identity.py','Scripts/StructTrain/TimeLearner/native_evidence.py',
    'Docs/StructTrain/AxoneTimeLearner/ConductionNativeGroupsProtocol.ru.md']
OWN += [SCRIPTS+n for n in ('conduction_matrix.py','run_conduction_reader.py','run_conduction_group_batch.py',
    'test_conduction_matrix.py','Prepare-Server15ConductionBatchSource.py')]
OWN += ['Docs/StructTrain/AxoneTimeLearner/ConductionMatrixDispatchProtocol.ru.md']


def need(v,reason):
    if not v:raise ValueError('conduction_envelope_'+reason)
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def bits(values):return [struct.pack('!d',v) for v in values]
def source_record(root,name):
    raw=(root/name).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()}
def source_name(span):return BASE+f'P5/all-spans-local-m4-source-v1/span{span}_uniform_managed.json'
def sources(root):return {s:json.loads((root/source_name(s)).read_bytes())['source_isi_s'] for s in SPANS}
def ticks(isi,frequency):
    elapsed=0.;result=[]
    for gap in isi:elapsed+=gap;result.append(math.ceil(elapsed*frequency-1e-9))
    return result
def sequence(template):return [*template,.04,*template[1:],.04,*template[1:]]


def cases(root):
    historical=sources(root);result=[]
    def add(family,carrier,frequency,nodes,pattern,isi,delay,window,span=None):
        short={'NAxoneChain':'chain','NAxoneChainAndDelay':'cad','NAxoneDelay':'ideal'}[carrier]
        tail=f'{short}_f{frequency}_n{nodes}_{pattern}_d{round(delay*1000)}ms'
        group=family+'_'+tail
        for repeat in range(3):
            value={'kind':'axone_conduction_operating_envelope_condition','schema_version':1,'id':group+f'_r{repeat}',
                'family':family,'carrier':carrier,'frequency_hz':frequency,'segments':nodes,'pattern':pattern,
                'source_isi_s':list(isi),'expected_source_ticks':ticks(isi,frequency),'delay_s':delay,'window_s':window,
                'maximum_association_lag_s':.65 if family=='delay_range' else .2,
                'cold_repeat_group':group,'cold_repeat_index':repeat,'repeats_are_independent_random_trials':False,
                'reset_policy':'fresh model initialization and reset before one declared sequence',
                'source_amplitude':1.,'source_pulse_width_s':.001,'source_frequency_deviation':0.,
                'source_dataset':'NDatasetMatrix','source_generator':'NPulseGeneratorTransit',
                'source_state_generation':1,'source_time_generation_s':window+1.,
                'source_packet_routing':'entire unchanged sequence on every path',
                'profile_input_record':source_record(root,BASE+'P1/recovery-alternative-profile-v1.json'),
                'historical_source_record':source_record(root,source_name(span)) if span is not None else None,
                'historical_span_ms':span,'runtime_execution_allowed':True,'learning_allowed':False,'classification_evaluated':False,
                'physiological_distance_assigned':False,'actual_native_execution_performed':False,'scientific_result':None}
            result.append(value)
    for carrier in ('NAxoneChain','NAxoneChainAndDelay'):
        delay=0. if carrier=='NAxoneChain' else .002
        for span in SPANS:
            for f in FREQUENCIES:add('historical_grid',carrier,f,3,'span'+str(span),historical[span],delay,.75 if span>=200 else .25,span)
            add('long_chain',carrier,20000,31,'span'+str(span),historical[span],delay,.75,span)
        for m in (2,4,8,16):add('coarse_dense',carrier,2000,3,f'm{m}_isi2ms',[.01]+[.002]*(m-1),delay,.25)
        for f in FREQUENCIES:
            add('continuous_history',carrier,f,3,'continuous_span480',sequence(historical[480]),delay,1.75,480)
            add('continuous_history',carrier,f,3,'continuous_m4_isi2ms',sequence([.01,.002,.002,.002]),delay,.25)
    for carrier in ('NAxoneDelay','NAxoneChainAndDelay'):
        for delay in DELAYS:
            for f in FREQUENCIES:
                for span in (25,480):add('delay_range',carrier,f,0 if carrier=='NAxoneDelay' else 2,
                    'span'+str(span),historical[span],delay,1.5,span)
    need(len(result)==len({r['id'] for r in result})==468,'complete_unique_inventory')
    for value in result:validate(value,historical)
    return result


def validate(value,historical):
    need(value.get('kind')=='axone_conduction_operating_envelope_condition' and type(value.get('schema_version')) is int and value['schema_version']==1,
        'condition_schema')
    f=value.get('frequency_hz');isi=value.get('source_isi_s');span=value.get('historical_span_ms')
    need(type(f) is int and f in FREQUENCIES and type(isi) is list and 1<=len(isi)<=16 and
        all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in isi),'clock_or_source')
    need(value['expected_source_ticks']==ticks(isi,f) and all(b-a>=round(.001*f) for a,b in zip(value['expected_source_ticks'],value['expected_source_ticks'][1:])),
        'source_ticks_or_overlap')
    if span is not None:
        need(type(span) is int and span in SPANS,'historical_duration')
        expected=sequence(historical[span]) if value['family']=='continuous_history' else historical[span]
        need(bits(isi)==bits(expected),'historical_binary64_changed')
    need(type(value['cold_repeat_index']) is int and 0<=value['cold_repeat_index']<3 and
        value['repeats_are_independent_random_trials'] is False,'cold_repeat_semantics')
    need(value['runtime_execution_allowed'] is True and value['learning_allowed'] is False and value['classification_evaluated'] is False and value['physiological_distance_assigned'] is False,
        'claim_scope')
    need(value['source_amplitude']==1. and value['source_pulse_width_s']==.001 and value['source_frequency_deviation']==0. and
        value['source_state_generation']==1 and value['source_time_generation_s']>value['window_s'],'source_settings')
    delay=value['delay_s'];carrier=value['carrier'];nodes=value['segments']
    need(carrier in ('NAxoneDelay','NAxoneChain','NAxoneChainAndDelay') and type(nodes) is int and
        ((carrier=='NAxoneDelay' and nodes==0) or (carrier!='NAxoneDelay' and nodes in (2,3,31))) and
        type(delay) in (int,float) and math.isfinite(delay) and 0<=delay<=.5,'carrier_geometry')
    maximum_delay=delay*max(1,nodes-1) if carrier!='NAxoneChain' else 0.
    need(sum(isi)+maximum_delay+.1<value['window_s'] and value['window_s']*f<=70000,'full_window_tail')


def generate(root,output):
    need(not output.exists(),'fresh_output_required');output.mkdir(parents=True)
    values=cases(root);files={}
    def put(name,value):
        raw=encoded(value);need(len(raw)<=1024**2,'file_size');path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
    rows=[]
    for value in values:
        name=DIRECTORY+'cases/'+value['id']+'.json';put(name,value);rows.append(source_record(output,name))
    manifest=DIRECTORY+'manifest.json';put(manifest,{'kind':'axone_conduction_operating_envelope_manifest','schema_version':1,
        'condition_count':468,'condition_records':rows,'new_native_execution_performed':False})
    names=set(OWN)|{source_name(s) for s in SPANS}
    records=[source_record(root,n) for n in sorted(names)]+rows+[source_record(output,manifest)]
    put(PROTOCOL,{'kind':'axone_conduction_operating_envelope_contract','schema_version':1,'protocol_id':'P1-operating-envelope-v1',
        'status':'source_only_use_bound_runtime_after_real_metadata_and_ten_process_controls','runtime_execution_allowed':False,
        'test_target':'Test_PulseLib_StorageComponents','expected_test_ids':[PREFIX+r['id'] for r in values],
        'source_records':records,'condition_manifest':manifest,'model_training_allowed':False,'classification_evaluated':False,
        'family_counts':{name:sum(v['family']==name for v in values) for name in sorted({v['family'] for v in values})},
        'conditions':468,'models_executed_by_generator':False,'scientific_result':None})
    put(ADMISSION,{'kind':'axone_conduction_operating_envelope_admission_contract','schema_version':1,
        'protocol_id':'P1-operating-envelope-admission-v1','runtime_execution_allowed':True,'test_target':'Test_PulseLib_StorageComponents',
        'expected_test_ids':['AxoneConductionEnvelopePlan.'+name for name in ('DeclaresAllFamilies','DeclaresThreeColdRepeats',
            'IncludesAllThreeCarriers','CoversThreeClocks','IncludesHalfSecondDelayAndContinuousSequences')],
        'source_records':records,'model_calculate_called_by_tests':False,'native_admission_executed':False,'scientific_result':None})
    return files
