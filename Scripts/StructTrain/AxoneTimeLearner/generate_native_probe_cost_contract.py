"""Freeze the physical paired cost check; generate source declarations only."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
PILOT='Tests/Integration/Libraries/Test_PulseLib_AxoneManagedPilot.cpp'
PROBE='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'

def record(path):
    raw=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,choices=(1,2,3,4,5),default=5)
    version=parser.parse_args().version
    pilot=(ROOT/PILOT).read_text(encoding='utf-8');probe=(ROOT/PROBE).read_text(encoding='utf-8')
    ids=['AxoneNativeProbeCheck.'+name for name in re.findall(r'TEST_F\(AxoneNativeProbeCheck,\s*(\w+)\)',probe)]
    if len(ids)!=10:raise ValueError('probe guard regression inventory changed')
    ids+=['AxoneManagedBuilderCheck.'+name for name in re.findall(r'TEST_F\(AxoneManagedBuilderCheck,\s*(\w+)\)',pilot)]
    ids+=['AxoneProbeCostCheck.'+name for name in re.findall(r'TEST_F\(AxoneProbeCostCheck,\s*(\w+)\)',pilot)]
    if len(ids)!=13 or len(set(ids))!=13:raise ValueError('cost inventory changed')
    if version>=4:
        ids+=['AxoneCalculationLoggingCheck.'+name for name in re.findall(r'TEST_F\(AxoneCalculationLoggingCheck,\s*(\w+)\)',pilot)]
        if len(ids)!=14 or len(set(ids))!=14:raise ValueError('logging regression inventory changed')
    core='Libraries/Nmsdk-PulseLib/Core/'
    files=[PILOT,PROBE,'Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
           'Tests/Integration/Support/ConsoleLikeInit.h','Tests/Integration/Libraries/CMakeLists.txt',
           'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
           'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
           *[core+name for name in ('TimeLearner/AxoneNativeProbe.h','TimeLearner/AxoneNativeProbe.cpp',
               'TimeLearner/AxoneNativeModelBuilder.h','TimeLearner/AxoneNativeModelBuilder.cpp',
               'TimeLearner/ModelIdentity.cpp','TimeLearner/ModelIdentity.h','TimeLearner/NativeCalculationPolicy.h',
               'TimeLearner/StorageProfiles.cpp','NAxoneTreeChain.cpp','NDatasetMatrix.cpp')]]
    if version>=3:files+=['Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/unified-validation-dependencies-v2.json',
                         'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15CorrectedEngineeringStages.ps1',
                         'Scripts/StructTrain/AxoneTimeLearner/generate_native_probe_cost_contract.py']
    value={'kind':'axone_native_probe_cost_logging_contract' if version>=4 else 'axone_native_probe_cost_contract','schema_version':1,'protocol_id':f'P2-native-probe-cost-v{version}',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,
           'source_records':[record(path) for path in files],
           'cost_test':'AxoneProbeCostCheck.PairedTimersPreserveEverySampleAndPhysicalGuard','guard_and_builder_regressions':12,
           'fixture':{'historical_span_ms':25,'M':4,'frequency_hz':20000,'end_tick':3000,'samples_per_window':3001,
               'receiver_capacity_f':25e-12,'receiver_threshold':1.,'source_class':'NPulseGeneratorTransit',
               'dataset_class':'NDatasetMatrix','whole_stream_to_every_path':True,'training':False,
               'builder':'ConstructAxoneLearnerModel','builder_recipe':'Same Specification as accepted M4 pilot before any training edit.'},
           'paired_measurement':{'pairs':3,'order':['disabled','enabled']*3,'whole_model_reset_before_each_window':True,
               'reset_physical_clock_to_zero':True,'initial_graph_and_parameters_identical':True,
               'all_csv_bytes_equal':True,'physical_calculate_called_with_both_timer_settings':True,
               'guard_skipping':False,'timer_disabled_default':True,
               'timed_check_sections':['context_lifetimes_schedule_ownership','tree_revision','receiver_revision','pattern_and_source_identity'],
               'external_phase_timers':['reset','begin','calculate','observe_including_callback','finish'],
               'observer_counters':['tree_full_reads','tree_cache_hits','receiver_full_reads','receiver_cache_hits'],
               'timing_scope':'Observe and Finish checks only; Begin identity construction is measured separately by the caller.',
               'performance_acceptance_threshold':None},
           'independent_reference':{'native_attempt':'managed-m4-pilot-full-ec479435-01',
               'case':'span25_c25pf','trial':'probe0','prefix_samples':3001,
               'require_every_csv_byte_including_header_equal':True,'fresh_model_not_training_replay':True},
           'maximum_wall_seconds':1800,'maximum_memory_bytes':2147483648,'maximum_expected_primary_bytes':67108864,
           'native_execution_performed':False,'scientific_result':None,
           'limitations':['Short physical window measures this graph and cannot establish a full-series speedup.',
               'Three pairs measure wall-clock variation, not independent training replicates.',
               'No guard is weakened; optimization requires a separate declared implementation and equivalence checks.']}
    if version>=4:value['logging_contrast']={'test_id':ids[-1],'pairs':3,'only_removed_system_bit':4,
        'logger_debug_enabled':True,'system_masks':[4294967295,4294967291]*3,'observer_timers_always_enabled':True,
        'all_twelve_csv_bytes_equal_to_reference':True,'restore_original_logger_after_test':True,
        'scope':'Clean SDK regression of both shared fixture paths after auxiliary contrast; production model code unchanged.'}
    target=ROOT/f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P2-native-probe-cost-v{version}.json'
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('freeze a new cost protocol version')
    target.write_bytes(payload);print(json.dumps({'native_cases':len(ids),'models_executed':False}))

if __name__=='__main__':main()
