"""Declare packet-conduction tests for the sealed selected profile; source generation only."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner"
CPP="Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp"
PROFILE=f"{BASE}/P1/recovery-selected-profile-v1.json"
DESTINATION=ROOT/BASE/"protocols/P1-recovery-followup-bursts-v1.json"

def record(path):
    data=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
    return {"workspace_path":path,"canonical_lf_bytes":len(data),"canonical_lf_sha256":hashlib.sha256(data).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--overwrite",action="store_true");args=parser.parse_args()
    profile=json.loads((ROOT/PROFILE).read_bytes())
    if profile['kind']!='axone_followup_profile_input' or profile['selection_available'] is not True:
        raise ValueError('sealed_profile_selection_required')
    patterns={"single":[.01],"m4_isi5ms":[.01,.005,.005,.005]}
    for count in (2,4,8,16):patterns[f"m{count}_isi2ms"]=[.01]+[.002]*(count-1)
    for span in (25,480):
        historical=json.loads((ROOT/BASE/f"P2/historical-patterns/span{span}ms.json").read_bytes())
        patterns[f"span{span}"]=[float(value) for value in historical['target']['historical_isi_decimal_s']]
    cases=[]
    for frequency in (20000,40000,100000):
        for carrier in ("NAxoneChain","NAxoneChainAndDelay"):
            declarations=[(n,"single") for n in (1,3,7,15,31)]
            declarations += [(3,name) for name in ("span25","span480","m2_isi2ms","m4_isi2ms","m4_isi5ms","m8_isi2ms","m16_isi2ms")]
            for length,pattern in declarations:
                identity=f"{carrier}_f{frequency}_n{length}_{pattern}"
                cases.append({"id":identity,"carrier":carrier,"frequency_hz":frequency,"segments":length,
                              "pattern":pattern,"source_isi_s":patterns[pattern],"window_s":.75 if pattern=="span480" else .25,
                              "internode_delay_s":.002 if carrier=="NAxoneChainAndDelay" else None,
                              "expected_test_id":"P1RecoveryFollowup/AxoneBurstDiagnostic.CapturesDeclaredBurstAndLengthCondition/"+identity})
    document={"kind":"axone_recovery_followup_burst_contract","schema_version":1,"protocol_id":"P1-recovery-followup-bursts-v1",
              "status":"source_prepared","test_target":"Test_PulseLib_StorageComponents",
              "profile_input":PROFILE,"selected_profile":profile['selected_profile'],
              "source_records":[record(path) for path in (CPP,PROFILE,"Tests/Integration/Libraries/AxoneHistoricalTargets.inc",
                      f"{BASE}/P2/historical-patterns/span25ms.json",f"{BASE}/P2/historical-patterns/span480ms.json")],
              "cases":cases,"expected_test_ids":[case['expected_test_id'] for case in cases],
              "source":{"dataset_class":"NDatasetMatrix","generator_class":"NPulseGeneratorTransit",
                        "state_generation":1,"time_generation_s":1,"delay_s":2,"amplitude":1,"pulse_width_s":.001,
                        "frequency_deviation":0,"loop":False,"advance_sample_after_burst":False},
              "parameter_intervention":"Use the sealed selected C and LT time constant on every node. Preserve the remaining effective stock physics and archive complete before/after identities.",
              "reset":"Full fresh root reset at time zero for every condition. No forced reset between pulses.",
              "recorded_signals":["tick","time","source","axon","every_segment_output"],
              "artifact_subdirectory":"AxoneBurstDiagnostic","event_threshold":.5,"temporal_association_lag_s":[0,.2],
              "capture_verdict":"Finite complete window, actual source, effective selected profile and unchanged physical identity. Packet conduction is measured, never required by capture assertions.",
              "profile_selection":"Deterministic exploratory selection from the completed 72-cell recovery grid; independent confirmation here applies to new chain/burst conditions, not global optimality.",
              "comparison":"The 60 overlapping conditions retain the previous baseline source, carrier, length, clock and window; the LT time constant changes. Additional M=2 and M=8 conditions have no earlier matched baseline.",
              "maximum_wall_seconds":10800,"maximum_memory_bytes":2*1024**3,"maximum_expected_primary_bytes":1024**3,
              "training":False,"receiver_present":False,"native_execution_performed":False,"scientific_result":None,
              "limitations":["One deterministic execution per condition, not independent random replications.",
                             "Reduced LT time constant changes output pulse width; subsequent nodes may respond differently.",
                             "A complete ordered temporal association is not proof of causal event identity.",
                             "No final carrier choice, morphology calibration, structural transaction or full P1 acceptance from capture alone."]}
    payload=(json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode('utf-8')
    if DESTINATION.exists() and DESTINATION.read_bytes()!=payload and not args.overwrite:
        raise FileExistsError('publish a new version or regenerate unpublished source inputs')
    DESTINATION.parent.mkdir(parents=True,exist_ok=True);DESTINATION.write_bytes(payload)
    print(json.dumps({'source_cases':len(cases),'model_execution_performed':False}))

if __name__=='__main__':main()
