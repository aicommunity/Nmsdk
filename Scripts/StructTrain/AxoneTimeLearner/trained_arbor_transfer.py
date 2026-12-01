"""Declare transfer controls for every P5 outcome, without running a model."""
from __future__ import annotations
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
SOURCE=BASE+'P8/trained-arbor-transfer-source-v1/'
PREVIOUS=BASE+'protocols/P8-arbor-foundations-v6.json'
SPANS=(25,50,100,200,480)
METHODS=('uniform_managed','uniform_teacher_plastic','uniform_teacher_frozen','uniform_activity_plastic','uniform_activity_frozen',
         'hetero_managed','hetero_teacher_plastic','hetero_teacher_frozen','hetero_activity_plastic','hetero_activity_frozen')
BINDING_TESTS=('PreservesEveryObjectParameterAndClockWithoutResetOrCalculation','KeepsTheExistingArchiveGraphAndImageClosure',
    'RejectsAnEmptyObservationIdentifierWithoutMutation','CannotHideAnAdditionalPhysicalReceiver',
    'RejectsADuplicateReceivingPathInsteadOfRepairingIt','RequiresAnExplicitResetAndLeavesTheRunningPacketAlone',
    'PreservesTheDeclaredPrimaryTreeOutputBoundary','KeepsTheWholeSingleReceiverWaveformInTheJointReadout')
PLAN_TESTS=('DeclaresAllFiftyOutcomesWithExactHistoricalInputs','SourceDeclarationCannotExecute',
    'ATrueFlagCannotSupplyMissingTrainingParents','RejectsAnInputVectorCopiedFromAnotherDuration','CannotSilentlyDropNegativeTrainingOutcomes')
OWN=[SCRIPTS+'trained_arbor_transfer.py',SCRIPTS+'Prepare-Server15TrainedArborTransferSource.py',SCRIPTS+'Run-Server15NativeGate.py',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborArchive.h','Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp','Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
    'Tests/Integration/Support/AxoneArborTransferPlan.h','Tests/Integration/Support/AxoneTrainedArborTransfer.inc',
    'Tests/Integration/Support/AxoneJsonIdentitySnapshot.h',
    'Tests/Integration/Support/AxoneEvaluationLineage.h',
    'Tests/Integration/Support/AxoneLocalEvaluationPlan.h','Docs/StructTrain/AxoneTimeLearner/TrainedArborTransferProtocol.ru.md']

def need(value,reason):
    if not value:raise RuntimeError(reason)

def read(path):return json.loads(Path(path).read_bytes())
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def ids():return [f'span{s}_{m}' for s in SPANS for m in METHODS]
def source_record(root,name):
    raw=(root/name).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()}
def numbers(value):
    need(type(value) is list and len(value)==4 and all(type(v) in (float,int) for v in value),'transfer_four_numbers')
    return [struct.pack('>d',v) for v in value]

def validate(c,training,corpus):
    need(c['kind']=='axone_trained_arbor_transfer_source' and c['runtime_execution_allowed'] is False and c['training_binding'] is None,
         'transfer_unbound_source_required')
    need(c['id'] in ids() and c['schema_version']==1 and c['id']==training['id'] and c['span_ms'] in SPANS and
         c['span_ms']==training['span_ms']==corpus['nominal_span_ms'] and
         all(c[k]==training[k] for k in ('method','role','plasticity_enabled')),'transfer_training_factors_changed')
    need(c['M']==training['M']==4 and c['frequency_hz']==training['frequency_hz']==corpus['frequency_hz']==20000 and
         c['end_tick']==training['end_tick']==30000 and
         numbers(c['source_isi_s'])==numbers(training['source_isi_s'])==numbers(corpus['target']['isi_s']) and
         numbers(c['expected_source_ticks'])==numbers(training['expected_source_ticks'])==numbers(corpus['target']['expected_source_ticks']),
         'transfer_exact_source_changed')
    need(c['windows_per_condition']==3 and c['expected_samples_per_window']==30001 and c['include_failed_training'] is True and
         all(c[k] is False for k in ('new_training','threshold_selection','classification_evaluated','training_attestation_transferred')),
         'transfer_observation_scope_changed')

def source_names(root):
    names={r['workspace_path'] for r in read(root/PREVIOUS)['source_records']}|set(OWN)|{PREVIOUS}
    names|={BASE+'P5/all-spans-local-m4-source-v1/'+case+'.json' for case in ids()}
    names|={BASE+f'P6/main-inputs-v1/span{s}_f20000.json' for s in SPANS}
    return sorted(names)

def generate(root,output):
    need(not output.exists(),'transfer_fresh_output_required');output.mkdir(parents=True)
    files={};configurations={}
    def write(name,value):
        raw=encoded(value);need(len(raw)<=1024**2 and name not in files,'transfer_output_bounds')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
    for case in ids():
        train_name=BASE+'P5/all-spans-local-m4-source-v1/'+case+'.json';training=read(root/train_name);span=training['span_ms']
        corpus_name=BASE+f'P6/main-inputs-v1/span{span}_f20000.json';corpus=read(root/corpus_name)
        c={k:deepcopy(training[k]) for k in ('id','span_ms','method','role','plasticity_enabled','M','frequency_hz','end_tick',
                                         'source_isi_s','expected_source_ticks','data_root','archive_id')}
        c.update(kind='axone_trained_arbor_transfer_source',schema_version=1,runtime_execution_allowed=False,
            training_source_record=source_record(root,train_name),corpus_record=source_record(root,corpus_name),training_binding=None,
            windows_per_condition=3,expected_samples_per_window=30001,new_training=False,threshold_selection=False,
            classification_evaluated=False,include_failed_training=True,training_attestation_transferred=False)
        validate(c,training,corpus);name=SOURCE+case+'.json';write(name,c);configurations[case]=source_record(output,name)
    write(SOURCE+'manifest.json',{'kind':'axone_trained_arbor_transfer_source_index','schema_version':1,'runtime_execution_allowed':False,
        'spans_ms':list(SPANS),'conditions':50,'total_planned_windows':150,'planned_samples':4500150,'M':4,
        'include_failed_training':True,'models_executed':False,'configurations':configurations})
    names=source_names(root);records=[source_record(root,name) for name in names]
    records += [source_record(output,name) for name in sorted(files)]
    def protocol(name,kind,tests,model):
        write(BASE+'protocols/'+name+'.json',{'kind':kind,'schema_version':1,'protocol_id':name,
            'test_target':'Test_PulseLib_StorageComponents','runtime_execution_allowed':True,'expected_test_ids':tests,
            'source_records':records,'model_calculate_called_by_tests':model,'scientific_matrix_complete':False,
            'trained_M4_transfer_executed':False})
    protocol('P8-single-receiver-arbor-binding-v1','axone_arbor_binding_contract',['AxoneArborBindingCheck.'+n for n in BINDING_TESTS],True)
    protocol('P8-trained-arbor-transfer-admission-v1','axone_trained_arbor_transfer_admission_contract',
             ['AxoneArborTransferPlan.'+n for n in PLAN_TESTS],False)
    return files
