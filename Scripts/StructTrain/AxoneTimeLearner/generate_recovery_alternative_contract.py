"""Declare the next ranked recovery profile and its prospective 12-condition chain screen."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
INITIAL=f'{BASE}/P1/recovery-selected-profile-v1.json'
PROFILE=f'{BASE}/P1/recovery-alternative-profile-v1.json'
CONTRACT=f'{BASE}/protocols/P1-recovery-alternative-screen-v1.json'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp'
FAILURE='Docs/StructTrain/AxoneTimeLearner/Attempts/recovery-followup-full-e275cdf7-01-analysis-01.archive.json'

def record(path):
    data=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()}

def publish(path,value,overwrite):
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8');target=ROOT/path
    if target.exists() and target.read_bytes()!=payload and not overwrite:raise FileExistsError('publish a new contract version')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--overwrite',action='store_true');args=parser.parse_args()
    initial=json.loads((ROOT/INITIAL).read_bytes());failure=json.loads((ROOT/FAILURE).read_bytes())
    if not (initial['selection_available'] is True and failure['status']['analysis_complete'] is True):raise ValueError('declared_previous_evidence_required')
    candidate=initial['ranking'][1]
    if not (candidate['controls_eligible'] is True and candidate['capacity_f']==2.5e-11 and candidate['lt_time_constant_s']==.00144
            and candidate['clean_pair_count']==12 and candidate['clean_2ms_frequency_count']==2):raise ValueError('next_existing_ranked_candidate_changed')
    profile=copy.deepcopy(initial)
    profile['selection_rule']='recovery-followup-next-ranked-v1';profile['selected_profile'].update(capacity_f=2.5e-11,lt_time_constant_s=.00144)
    profile.update(initial_profile_input=INITIAL,initial_profile_sha256=record(INITIAL)['canonical_lf_sha256'],selected_original_rank=2,
                   previous_chain_analysis_pointer=FAILURE,previous_chain_analysis_manifest_sha256=failure['manifest']['sha256'],
                   prospective_rule='After the first ranked profile failed propagation past node one, evaluate the next previously eligible ranked profile. This is exploratory and not independent discovery validation.',
                   chain_conduction_accepted=False)
    publish(PROFILE,profile,args.overwrite)
    historical=json.loads((ROOT/BASE/'P2/historical-patterns/span25ms.json').read_bytes())
    patterns={'single':[.01],'span25':[float(x) for x in historical['target']['historical_isi_decimal_s']], 'm4_isi2ms':[.01,.002,.002,.002]}
    cases=[]
    for f in (20000,40000):
        for carrier in ('NAxoneChain','NAxoneChainAndDelay'):
            for pattern,isi in patterns.items():
                name=f'{carrier}_f{f}_n3_{pattern}'
                cases.append({'id':name,'carrier':carrier,'frequency_hz':f,'segments':3,'pattern':pattern,'source_isi_s':isi,
                              'window_s':.25,'internode_delay_s':.002 if carrier=='NAxoneChainAndDelay' else None,
                              'expected_test_id':'P1RecoveryAlternative/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/'+name})
    contract={'kind':'axone_recovery_alternative_screen_contract','schema_version':1,'protocol_id':'P1-recovery-alternative-screen-v1',
              'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','profile_input':PROFILE,'selected_profile':profile['selected_profile'],
              'source_records':[record(path) for path in (CPP,PROFILE,'Tests/Integration/Libraries/AxoneHistoricalTargets.inc',f'{BASE}/P2/historical-patterns/span25ms.json')],
              'cases':cases,'expected_test_ids':[c['expected_test_id'] for c in cases],
              'source':{'dataset_class':'NDatasetMatrix','generator_class':'NPulseGeneratorTransit','amplitude':1,'pulse_width_s':.001,
                        'state_generation':1,'time_generation_s':1,'delay_s':2,'frequency_deviation':0,'loop':False,'advance_sample_after_burst':False},
              'parameter_intervention':'C of both channels = 25 pF and LT time constant = 1.44 ms at every node; all other node physics must match the existing isolated recovery profile.',
              'reset':'Fresh full root reset at zero for each condition; no reset between pulses.',
              'recorded_signals':['tick','time','source','axon','every_segment_output'],'artifact_subdirectory':'AxoneBurstDiagnostic',
              'event_threshold':.5,'temporal_association_lag_s':[0,.2],
              'prospective_extension_rule':'Only after all 12 captures are independently valid and every node and terminal preserves all source events without censoring or ambiguous associations, declare the remaining length/frequency/full-packet confirmation. Otherwise retain the failure and investigate; do not call the carrier accepted.',
              'maximum_wall_seconds':1800,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':128*1024**2,
              'native_execution_performed':False,'training':False,'receiver_present':False,'scientific_result':None,
              'limitations':['One deterministic execution per condition.','A successful isolated pair does not imply successful regeneration along a chain.',
                             'This screen does not choose a final carrier or establish neurophysiological validity.','The full prior 72-condition negative result remains unchanged.']}
    publish(CONTRACT,contract,args.overwrite);print(json.dumps({'source_cases':len(cases),'model_execution_performed':False}))

if __name__=='__main__':main()
