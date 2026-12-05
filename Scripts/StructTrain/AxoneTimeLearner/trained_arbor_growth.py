"""Declare real-P5 attachment/rollback measurements, without executing models."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import trained_arbor_transfer as transfer

BASE=transfer.BASE;SCRIPTS=transfer.SCRIPTS
SOURCE=BASE+'P8/trained-arbor-growth-source-v1/'
RUNTIME=BASE+'P8/trained-arbor-growth-v1/'
ADMISSION='P8-trained-arbor-growth-admission-v4'
FOUNDATIONS='P8-trained-arbor-growth-foundations-v2'
PLAN_TESTS=('AllFiftyHostsRetainAllTenOutcomeKinds','SourceCannotExecute','RuntimeFlagCannotSupplyActualParents',
    'DifferentDurationCannotBecomeADonor','CannotSkipTheIntermediateRetentionWindows','CannotReplaceAnInputByOneUlp')
OWN=[SCRIPTS+'trained_arbor_growth.py','Tests/Integration/Support/AxoneArborGrowthPlan.h',
    'Tests/Integration/Support/AxoneTrainedArborGrowth.inc','Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthProtocol.ru.md',
    SCRIPTS+'arbor_growth_audit.py',SCRIPTS+'test_arbor_growth_audit.py',
    'Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthAuditProtocol.ru.md',
    SCRIPTS+'arbor_growth_runtime.py',SCRIPTS+'analyze_arbor_growth.py',SCRIPTS+'test_arbor_growth_runtime.py',
    'Docs/StructTrain/AxoneTimeLearner/TrainedArborGrowthRuntimeProtocol.ru.md']

def need(value,reason):
    if not value:raise RuntimeError('arbor_growth_'+reason)

def donor_ids(host):
    span=host.split('_',1)[0];members=[span+'_'+m for m in transfer.METHODS]
    need(host in members,'unknown_host');offset=members.index(host)
    return [members[(offset+i)%len(members)] for i in range(1,16)]

def validate(c,prototype):
    need(c['kind']=='axone_trained_arbor_growth_source' and c['runtime_execution_allowed'] is False and
        c['training_bindings'] is None and c['transfer_bindings'] is None,'unbound_source_required')
    need(c['schema_version']==1 and c['id']==prototype['id'] and c['id'] in transfer.ids() and
        all(c[k]==prototype[k] for k in ('span_ms','M','frequency_hz','end_tick')) and
        transfer.numbers(c['source_isi_s'])==transfer.numbers(prototype['source_isi_s']) and
        transfer.numbers(c['expected_source_ticks'])==transfer.numbers(prototype['expected_source_ticks']),'exact_host_source_changed')
    need(c['donor_ids']==donor_ids(c['id']) and len(set([c['id'],*c['donor_ids']]))==10,'all_ten_actual_outcomes_required')
    need(c['receiver_checkpoints']==[1,2,4,8,16] and c['attachment_segment']==1 and
        c['attachment_section_policy']=='original_host_root_section' and c['rollback_before_each_attachment'] is True and
        c['retention_after_every_attachment'] is True and c['cold_replay_at_each_checkpoint'] is True and
        c['windows_per_condition']==36 and c['receiver_windows_per_condition']==287 and
        c['expected_samples_per_window']==30001,'measurement_inventory_changed')
    need(c['include_failed_training'] is True and c['copies_are_independent_training_replicates'] is False and
        all(c[k] is False for k in ('new_training','threshold_selection','classification_evaluated','training_attestation_transferred')),
        'scientific_scope_changed')

def source_names(root):return sorted(set(transfer.source_names(root))|set(OWN)|
    {transfer.SOURCE+case+'.json' for case in transfer.ids()}|{transfer.SOURCE+'manifest.json'})

def generate(root,output):
    root=Path(root);output=Path(output);need(not output.exists(),'fresh_output_required');output.mkdir(parents=True)
    files={};configurations={}
    def write(name,value):
        raw=transfer.encoded(value);need(len(raw)<=1024**2 and name not in files,'file_bounds')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
    for host in transfer.ids():
        name=transfer.SOURCE+host+'.json';prototype=transfer.read(root/name)
        c={k:deepcopy(prototype[k]) for k in ('id','span_ms','M','frequency_hz','end_tick','source_isi_s',
            'expected_source_ticks','data_root','archive_id')}
        c.update(kind='axone_trained_arbor_growth_source',schema_version=1,runtime_execution_allowed=False,
            host_transfer_source_record=transfer.source_record(root,name),training_bindings=None,transfer_bindings=None,
            donor_ids=donor_ids(host),receiver_checkpoints=[1,2,4,8,16],attachment_segment=1,
            attachment_section_policy='original_host_root_section',rollback_before_each_attachment=True,
            retention_after_every_attachment=True,cold_replay_at_each_checkpoint=True,
            windows_per_condition=36,receiver_windows_per_condition=287,expected_samples_per_window=30001,
            include_failed_training=True,copies_are_independent_training_replicates=False,new_training=False,
            threshold_selection=False,classification_evaluated=False,training_attestation_transferred=False)
        validate(c,prototype);write(SOURCE+host+'.json',c);configurations[host]=transfer.source_record(output,SOURCE+host+'.json')
    write(SOURCE+'manifest.json',{'kind':'axone_trained_arbor_growth_source_index','schema_version':1,
        'runtime_execution_allowed':False,'models_executed':False,'conditions':50,'spans_ms':list(transfer.SPANS),
        'receiver_checkpoints':[1,2,4,8,16],'planned_windows':1800,'planned_samples':54001800,
        'planned_receiver_windows':14350,'independent_training_replicates_added':0,'include_failed_training':True,
        'configurations':configurations})
    records=[transfer.source_record(root,n) for n in source_names(root)]
    records += [transfer.source_record(output,n) for n in sorted(files)]
    name=ADMISSION
    write(BASE+'protocols/'+name+'.json',{'kind':'axone_trained_arbor_growth_admission_contract','schema_version':1,
        'protocol_id':name,'test_target':'Test_PulseLib_StorageComponents','runtime_execution_allowed':True,
        'expected_test_ids':['AxoneArborGrowthPlan.'+n for n in PLAN_TESTS],'source_records':records,
        'model_calculate_called_by_tests':False,'scientific_matrix_complete':False,'trained_M4_growth_executed':False})
    tests=read_foundation_tests(root)
    write(BASE+'protocols/'+FOUNDATIONS+'.json',{'kind':'axone_trained_arbor_growth_foundations_contract',
        'schema_version':1,'protocol_id':FOUNDATIONS,'test_target':'Test_PulseLib_StorageComponents',
        'runtime_execution_allowed':True,'expected_test_ids':tests,'source_records':records,
        'model_calculate_called_by_tests':True,'scientific_matrix_complete':False,'trained_M4_growth_executed':False})
    return files

def read_foundation_tests(root):
    tests=transfer.read(root/transfer.PREVIOUS)['expected_test_ids']+['AxoneArborBindingCheck.'+n for n in transfer.BINDING_TESTS]+[
        'AxoneArborGrowthPlan.'+n for n in PLAN_TESTS]
    need(len(tests)==len(set(tests))==120,'exact_foundation_inventory');return tests
