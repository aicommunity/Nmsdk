"""Declare higher-clock numerical refinement after the measured C25 chain comparison."""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp'
PROFILE=f'{BASE}/P1/recovery-alternative-profile-v1.json'
POINTER='Docs/StructTrain/AxoneTimeLearner/Attempts/recovery-confirmation-full-40f8a44b-01-analysis-01.archive.json'
TARGET=ROOT/BASE/'protocols/P1-recovery-convergence-v1.json'

def record(path):
    payload=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(payload),'canonical_lf_sha256':hashlib.sha256(payload).hexdigest()}

def main():
    source=json.loads((ROOT/BASE/'protocols/P1-recovery-alternative-confirmation-v1.json').read_bytes())
    profile=json.loads((ROOT/PROFILE).read_bytes());pointer=json.loads((ROOT/POINTER).read_bytes())
    if pointer['status']['analysis_complete'] is not True:raise ValueError('completed_confirmation_required')
    templates=[case for case in source['cases'] if case['frequency_hz']==100000 and case['segments']==3 and
               case['pattern'] in ('single','span25','m4_isi2ms')]
    if len(templates)!=6:raise ValueError('two_carrier_three_pattern_reference_required')
    cases=[]
    for frequency in (200000,500000,1000000):
        for template in templates:
            case=copy.deepcopy(template);case['frequency_hz']=frequency
            case['id']=f"{case['carrier']}_f{frequency}_n3_{case['pattern']}"
            case['expected_test_id']='P1RecoveryConvergence/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/'+case['id']
            cases.append(case)
    value={'kind':'axone_recovery_convergence_contract','schema_version':1,'protocol_id':'P1-recovery-convergence-v1',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','profile_input':PROFILE,
           'selected_profile':profile['selected_profile'],'cases':cases,'expected_test_ids':[c['expected_test_id'] for c in cases],
           'source_records':[record(path) for path in (CPP,PROFILE,'Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
                                                     f'{BASE}/P2/historical-patterns/span25ms.json')],
           'prerequisite_analysis_pointer':POINTER,'prerequisite_analysis_manifest_sha256':pointer['manifest']['sha256'],
           'question':'Quantify the observed clock dependence for a single event and complete M=4 packets at finer supported steps; do not infer convergence from equal event counts.',
           'source':source['source'],'reset':source['reset'],'recorded_signals':source['recorded_signals'],
           'artifact_subdirectory':'AxoneBurstDiagnostic','event_threshold':.5,'temporal_association_lag_s':[0,.2],
           'comparison':{'reference_frequencies_hz':[20000,40000,100000],'new_frequencies_hz':[200000,500000,1000000],
                         'patterns':['single','span25','m4_isi2ms'],'nodes':3,'whole_window_s':.25,
                         'unchanged':'Same source continuous-time ISI declarations, pulse width/amplitude, capacity, LT physics, nodes and 2 ms CAD internodes.',
                         'sampling':'Actual source onset quantization is measured separately. No native result is interpolated or replaced by an analytic delay.',
                         'claims':'Report counts, all event times, lags and widths on each grid. Finite-grid refinement and channel admission do not prove a continuous-time limit or global nonlinear stability.'},
           'maximum_wall_seconds':10800,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':512*1024**2,
           'native_execution_performed':False,'training':False,'receiver_present':False,'scientific_result':None,
           'limitations':['Exploratory numerical refinement motivated by the already measured frequency dependence.',
                          'The denser M=8/M=16 losses remain recorded boundaries; this block tests the main M=4 regime.',
                          'The Rdk microsecond clock limits the finest declared step to 1 microsecond.',
                          'No final biological interpretation or main training acceptance from these observations alone.']}
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if TARGET.exists() and TARGET.read_bytes()!=payload:raise FileExistsError('publish a new convergence contract version')
    TARGET.write_bytes(payload);print(json.dumps({'source_native_cases':len(cases),'model_execution_performed':False}))

if __name__=='__main__':main()
