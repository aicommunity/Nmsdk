"""Declare Classic/Branch main training without inventing runtime admission."""
from __future__ import annotations
import hashlib
import json

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
OUTPUT=BASE+'P4/main-dendritic-training-source-v1/'
INDEX=BASE+'P4/main-dendritic-training-index.json'
PROTOCOL=BASE+'protocols/P4-main-dendritic-training-source-v1.json'
ADMISSION=BASE+'protocols/P4-main-dendritic-training-admission-v1.json'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
PLAN_TESTS=['AdmitsCanonicalClassic','AdmitsCanonicalBranchAliases','AdmitsHeterogeneousMappedState','RejectsUnboundSource',
    'RejectsScalarBudgetConversion','RejectsTargetOnlyClaim','RejectsBranchAllBankTrainingClaim','RejectsChangedAnchor','RejectsChangedPhysicalBudget']


def need(value,reason):
    if not value:raise ValueError(reason)


def allocation(actual,inputs=4):
    need(type(actual) is int and actual in (128,512,2048) and inputs==4,'dendritic_main_budget_domain')
    width=inputs+2;groups=actual//width
    return {'physical_packet_limit':actual,'packets_per_group':width,'maximum_groups':groups,
        'reference_logical_probes':inputs,'search_logical_probes':groups-inputs,'fresh_final_logical_probes':inputs,
        'reference_physical_cost_if_complete':inputs*width,'fresh_final_physical_cost_if_complete':inputs*width,
        'unusable_packet_remainder':actual-groups*width,'all_auxiliary_windows_count':True}


def contract(method):
    return {'supersedes_unexecuted_v1_training_flags':True,'only_target_presented':False,
        'target_and_declared_omit_one_only':True,'cal_or_test_used_for_training':False,
        'all_banks_receive_each_training_packet':method=='classic',
        'branch_overlay':'selected_physical_bank_only_with_exact_restoration' if method=='branch' else None,
        'reference_window_policy':'source_onset_minus_1ms_plus_60ms','candidate_window_policy':'declared-native-envelope-window-v2',
        'amplitude_target_policy':'fresh_initial_composite_reference','input_traversal':'sequential',
        'invalid_window_policy':'advance_rejected_candidate_window','pure_carrier_contrast_eligible':False,
        'nominal_and_cal_test_graph_receives_full_packet':True,
        'controlled_learning_contrast_requires_separate_reference_and_wave_matching':True}


def validate(c,inp,corpus):
    need(c['kind']=='dendritic_main_training_configuration' and c['runtime_execution_allowed'] is True,'dendritic_main_unbound_configuration')
    need(inp['method'] in ('classic','branch') and c['id']==inp['id'] and c['paired_input_fingerprint_sha256']==inp['input_fingerprint_sha256'] and
        c['corpus_record']==inp['corpus_record'],'dendritic_main_source_binding')
    need(c['composite_budget']==allocation(inp['training']['maximum_actual_presentations']),'dendritic_main_composite_budget_mismatch')
    need(c['effective_training_contract']==contract(inp['method']),'dendritic_main_intervention_contract_mismatch')
    need(inp['frequency_hz']==corpus['frequency_hz']==20000 and inp['M']==corpus['M']==4 and
        len(corpus['target']['isi_s'])==4 and all(v>0 for v in corpus['target']['isi_s']),'dendritic_main_four_pulse_source')
    maximum=128 if inp['receiver_capacity_f']==1e-9 else 512
    need(inp['receiver_capacity_f'] in (1e-9,25e-12) and c['maximum_passive_length']==maximum,'dendritic_main_measured_length_domain')
    initial=inp['initial_state'];lengths=initial['passive_attachments']
    need(len(lengths)==4 and all(type(n) is int and 1<=n<=maximum for n in lengths) and lengths[-1]==1 and
        initial['synapses_per_physical_bank']==1 and initial['resistance_ohm']==86e6,'dendritic_main_initial_model')
    if inp['method']=='branch':need(lengths==sorted(lengths,reverse=True),'dendritic_main_branch_order')
    need(inp['training']['amplitude_absolute_tolerance']==1e-5 and inp['training']['amplitude_relative_tolerance']==0.,'dendritic_main_amplitude_tolerance')
    limits=c['execution_limits']
    need(isinstance(limits,dict) and limits.get('maximum_wall_seconds',0)>0 and limits.get('maximum_retained_primary_bytes',0)>0,
        'dendritic_main_resources_unbound')


def generate(source,output):
    need(not output.exists(),'dendritic_main_fresh_source_output');output.mkdir(parents=True);files=[]
    def write(name,value):
        raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();path=output/name
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files.append(name)
        return {'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()}
    manifest=json.loads((source/(BASE+'P4/main-matrix-inputs-v1/manifest.json')).read_bytes());configs={}
    for record in manifest['cases']:
        raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==record['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==record['canonical_lf_sha256'],'dendritic_main_original_input_changed')
        inp=json.loads(raw)
        if inp['method']=='axone':continue
        c={'kind':'dendritic_main_training_source_configuration','schema_version':1,'id':inp['id'],'method':inp['method'],
            'runtime_execution_allowed':False,'status':'source_only_requires_native_admission_memory_envelope_and_binding',
            'source_condition_record':record,'paired_input_fingerprint_sha256':inp['input_fingerprint_sha256'],
            'corpus_record':inp['corpus_record'],'frequency_hz':20000,'end_tick':30000,
            'composite_budget':allocation(inp['training']['maximum_actual_presentations']),
            'effective_training_contract':contract(inp['method']),
            'superseded_v1_flags':['training.only_target_presented','source.one_generator_full_packet_to_every_physical_path'],
            'maximum_passive_length':128 if inp['receiver_capacity_f']==1e-9 else 512,
            'reference_image_recipe':'same StorageProfileSpec body physics as accepted independent receiver kernels; topology differs',
            'execution_limits':None,'retained_primary_memory_envelope_measured':False,
            'required_policy_analysis_pointer':None,'native_declaration_admission_pointer':None,
            'data_root':r'E:\Nmsdk-AxoneTimeLearner-Data','archive_id':'7d37d9df-beda-4bdd-9cc2-7068e364f154',
            'models_executed':False,'scientific_result':None}
        configs[inp['id']]=write(OUTPUT+inp['id']+'.json',c)
    need(len(configs)==520,'dendritic_main_condition_inventory')
    write(INDEX,{'kind':'dendritic_main_training_index','schema_version':1,'runtime_execution_allowed':False,'configurations':configs,
        'models_executed':False,'all_three_methods_matrix_complete':False})
    old=json.loads((source/(BASE+'protocols/P4-main-axone-training-source-v1.json')).read_bytes())
    names={r['workspace_path'] for r in old['source_records']};names.update(r['workspace_path'] for r in configs.values());names.add(INDEX)
    names.update([SCRIPTS+'generate_main_dendritic_source.py',SCRIPTS+'Prepare-Server15MainDendriticSource.py',
        'Tests/Integration/Support/DendriticMainTrainingPlan.h','Tests/Integration/Support/DendriticMainTraining.inc',
        'Docs/StructTrain/AxoneTimeLearner/MainDendriticTrainingProtocol.ru.md'])
    records=[]
    for name in sorted(names):
        path=output/name if (output/name).exists() else source/name;raw=path.read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    body={'schema_version':1,'test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'models_executed':False,'scientific_result':None,'pure_carrier_learning_contrast_claimed':False,
        'physical_packet_budget_includes_all_reference_omit_candidate_recovery_and_final_windows':True}
    write(PROTOCOL,dict(body,kind='dendritic_main_training_source_declaration',protocol_id='P4-main-dendritic-training-source-v1',runtime_execution_allowed=False,
        expected_test_ids=['P4Dendritic/MainDendriticStudy.TrainAndExportDeclaredCondition/'+n for n in sorted(configs)]))
    write(ADMISSION,dict(body,kind='dendritic_main_training_admission_contract',protocol_id='P4-main-dendritic-training-admission-v1',runtime_execution_allowed=True,
        model_calculate_called_by_tests=False,expected_test_ids=['P4DendriticPlan.'+name for name in PLAN_TESTS]))
    return files
