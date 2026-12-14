"""Declare the fixed-delay receiver pilot; generate source inputs only."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE="Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner"
CPP="Tests/Integration/Libraries/Test_PulseLib_AxoneIdealReceiver.cpp"
DESTINATION=ROOT/BASE/"protocols/P2-ideal-receiver-v1.json"

def record(path):
    payload=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
    return {"workspace_path":path,"canonical_lf_bytes":len(payload),
            "canonical_lf_sha256":hashlib.sha256(payload).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite",action="store_true");args=parser.parse_args()
    cases=[]
    for span in (25,480):
        for name,capacity in (("slow",1e-9),("fast",2.5e-11)):
            identity=f"span{span}_{name}"
            cases.append({"id":identity,"nominal_span_ms":span,"capacity_f":capacity,
                          "manual_delay_config":f"{BASE}/P2/manual-delay-calibrated-v1/span{span}_f20000.json",
                          "expected_test_id":"P2Receiver/AxoneIdealReceiver.CapturesTargetAndSilentControlWithoutTraining/"+identity})
    document={"kind":"axone_ideal_receiver_contract","schema_version":1,"protocol_id":"P2-ideal-receiver-v1",
              "status":"source_prepared","test_target":"Test_PulseLib_StorageComponents",
              "source_records":[record(path) for path in (CPP,
                  "Libraries/Nmsdk-PulseLib/Core/NPulseLTZoneCommon.h",
                  f"{BASE}/P2/manual-delay-calibrated-v1/span25_f20000.json",
                  f"{BASE}/P2/manual-delay-calibrated-v1/span480_f20000.json")],
              "cases":cases,"expected_test_ids":[case["expected_test_id"] for case in cases],
              "frequency_hz":20000,"window_s":1.1,"phase_order":["silent","target"],
              "unused_matrix_slot":-1,"source_count_assertions":[0,4],
              "source":{"dataset_class":"NDatasetMatrix","generator_class":"NPulseGeneratorTransit",
                        "amplitude":1,"pulse_width_s":.001,"frequency_deviation":0,
                        "state_generation":1,"time_generation_s":1,"delay_s":2,
                        "loop":False,"advance_sample_after_burst":False,
                        "use_transit_signal":False,"use_pattern_output":False},
              "paths":{"carrier":"NAxoneDelay","count":4,"routing":"Every input event reaches every path.",
                       "delays":"Previously calibrated committed input configs; no receiver-driven tuning.",
                       "selected_event":"Event i on path i; exact common arrival tick from the committed config."},
              "receiver":{"base_image":"NSPNeuronGen","body_base_image":"NPMembraneBio","soma_parts":4,
                          "dendrite_lengths":[1,1,1,1],"synapses_per_terminal":1,"synapse_resistance_ohm":86e6,
                          "threshold":.0117,"threshold_rule":"fixed before the pilot; no classification calibration",
                          "exc_resistance_ohm":1e7,"inh_resistance_ohm":1e8,
                          "resting_resistance_ohm":[1e7,1e8],"feedback_gain":2,
                          "exc_and_inh_capacity_f":"case.capacity_f","use_average_potential":True,
                          "synapse_secretion_tc_s":.001,"synapse_dissociation_tc_s":.001},
              "reset":"Full root reset at time zero for each phase; identical effective receiver identity before and after.",
              "recorded_columns":["tick","time","source","path1","path2","path3","path4",
                                  "soma1","soma2","soma3","soma4","dendrite1","dendrite2","dendrite3","dendrite4",
                                  "lt_input","neuron_output"],
              "response_features":{"extractor":"TimeLearner.ExtractMeasuredResponse","minimum_amplitude":1e-6,
                                   "baseline":"Measured after the phase reset, before Calculate.",
                                   "assignment":"All positive maxima remain unassigned to individual input events.",
                                   "clipping":"Preserve global/boundary flags; a finite 1.1 s window is not proof of complete relaxation."},
              "artifact_subdirectory":"AxoneIdealReceiver","maximum_wall_seconds":1800,
              "maximum_memory_bytes":2*1024**3,"maximum_expected_primary_bytes":256*1024**2,
              "capture_verdict":"Finite complete traces, actual source controls, full edge-preserving delay transfer and unchanged receiver identity. No required neuronal output count.",
              "training":False,"classification_assessed":False,"native_execution_performed":False,"scientific_result":None,
              "limitations":["Four deterministic conditions and two phases per condition; not independent random replications.",
                             "Only the two endpoint historical spans; no distractors, threshold calibration, normalization or learned parameters.",
                             "Ideal FIFO delays set a diagnostic baseline; they do not establish physiological conduction or trainable tree performance.",
                             "Not the complete P2 acceptance and not P3/P4 comparison with dendritic learners."]}
    payload=(json.dumps(document,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")
    if DESTINATION.exists() and DESTINATION.read_bytes()!=payload and not args.overwrite:
        raise FileExistsError("publish a new version or explicitly regenerate unpublished inputs")
    DESTINATION.parent.mkdir(parents=True,exist_ok=True);DESTINATION.write_bytes(payload)
    print(json.dumps({"source_cases":4,"presentations":8,"model_execution_performed":False}))

if __name__=="__main__":main()
