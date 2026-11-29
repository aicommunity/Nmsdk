"""Declare the remaining 60 chain/burst conditions after the positive prospective screen."""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp'
PROFILE=f'{BASE}/P1/recovery-alternative-profile-v1.json'
POINTER='Docs/StructTrain/AxoneTimeLearner/Attempts/recovery-alternative-full-18c3e23b-01-analysis-01.archive.json'
TARGET=ROOT/BASE/'protocols/P1-recovery-alternative-confirmation-v1.json'

def record(path):
    data=(ROOT/path).read_bytes().replace(b'\r\n',b'\n');return {'workspace_path':path,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()}

def main():
    original=json.loads((ROOT/BASE/'protocols/P1-recovery-followup-bursts-v1.json').read_bytes())
    screen=json.loads((ROOT/BASE/'protocols/P1-recovery-alternative-screen-v1.json').read_bytes())
    profile=json.loads((ROOT/PROFILE).read_bytes());pointer=json.loads((ROOT/POINTER).read_bytes())
    if not(pointer['status']['analysis_complete'] is True and profile['selected_profile']==screen['selected_profile']):raise ValueError('completed_screen_declaration_required')
    used={c['id'] for c in screen['cases']};cases=[copy.deepcopy(c) for c in original['cases'] if c['id'] not in used]
    if len(cases)!=60 or len(used)!=12 or len({c['id'] for c in cases}|used)!=72:raise ValueError('prospective_confirmation_inventory_changed')
    for case in cases:case['expected_test_id']='P1RecoveryConfirmation/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/'+case['id']
    value={'kind':'axone_recovery_alternative_confirmation_contract','schema_version':1,'protocol_id':'P1-recovery-alternative-confirmation-v1',
           'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','profile_input':PROFILE,'selected_profile':profile['selected_profile'],
           'source_records':[record(p) for p in (CPP,PROFILE,'Tests/Integration/Libraries/AxoneHistoricalTargets.inc',
                f'{BASE}/P2/historical-patterns/span25ms.json',f'{BASE}/P2/historical-patterns/span480ms.json')],
           'prerequisite_analysis_pointer':POINTER,'prerequisite_analysis_manifest_sha256':pointer['manifest']['sha256'],
           'prerequisite_scientific_result':'All 12 independently valid screen conditions preserved every source event at every node and terminal.',
           'cases':cases,'expected_test_ids':[c['expected_test_id'] for c in cases],'source':original['source'],
           'parameter_intervention':'Use C=25 pF for both channels and LT time constant=1.44 ms on every node. Other complete node physics must match the existing isolated recovery profile.',
           'reset':original['reset'],'recorded_signals':original['recorded_signals'],'artifact_subdirectory':'AxoneBurstDiagnostic',
           'event_threshold':.5,'temporal_association_lag_s':[0,.2],
           'comparison':'With the completed 12-condition screen, covers the same 72-condition grid as the failed first-ranked profile. Relative to the original 60-condition stabilized baseline only C changes; relative to the first-ranked profile both C and LT time constant change.',
           'capture_verdict':'Finite complete recorded signals and unchanged declared physics; actual conduction is independently measured, never required as a capture assertion.',
           'maximum_wall_seconds':10800,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':1024**3,
           'native_execution_performed':False,'training':False,'receiver_present':False,'scientific_result':None,
           'limitations':['No deterministic rerun of the already completed 12 screen conditions.','One execution per condition, not independent random replication.',
                          'Numerical coefficients, conduction, neurophysiological interpretation and carrier selection remain separate claims.','No training or full P1 acceptance from capture alone.']}
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    if TARGET.exists() and TARGET.read_bytes()!=payload:raise FileExistsError('publish a new confirmation version')
    TARGET.write_bytes(payload);print(json.dumps({'source_cases':len(cases),'model_execution_performed':False}))
if __name__=='__main__':main()
