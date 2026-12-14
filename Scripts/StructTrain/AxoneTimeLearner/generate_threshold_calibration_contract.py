"""Declare shared measured LT calibration and an independent engineering replay matrix."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp'

def record(path):
    data=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
    return {'workspace_path':path,'canonical_lf_bytes':len(data),'canonical_lf_sha256':hashlib.sha256(data).hexdigest()}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,choices=(1,2,3),default=3)
    version=parser.parse_args().version
    inherited_path=f'{BASE}/P6-learned-readout-v{3 if version>=2 else 2}.json';old=json.loads((ROOT/inherited_path).read_bytes())
    cases=['AxoneCalibrationCheck.'+name for name in re.findall(r'TEST_F\(AxoneCalibrationCheck,\s*(\w+)\)',(ROOT/CPP).read_text(encoding='utf-8'))]
    ids=old['expected_test_ids']+cases
    if len(cases)!=5 or len(ids)!=63 or len(set(ids))!=63:raise ValueError('threshold calibration inventory changed')
    files=sorted({*(r['workspace_path'] for r in old['source_records']),
        *('Libraries/Nmsdk-PulseLib/Core/TimeLearner/'+name for name in (
            'AxoneRecognitionCapture.h','AxoneRecognitionCapture.cpp','AxoneThresholdCalibration.h','AxoneThresholdCalibration.cpp',
            'NativeCalibrationProposal.h','NativeCalibrationProposal.cpp','NativeCalibrationAssessment.h','NativeCalibrationAssessment.cpp',
            'NativeCalibrationCriterion.h','NativeRecognitionTrial.h','NativeRecognitionTrial.cpp',
            'NativeRecognitionObservationValidation.h','NativeRecognitionObservationValidation.cpp','NativeThresholdSupport.h')),
        *('Scripts/StructTrain/AxoneTimeLearner/'+name for name in (
            'Analyze-Server15ThresholdCalibration.py','Analyze-Server15ThresholdCalibrationWhenSealed.ps1',
            'Validate-Server15ThresholdCalibration.ps1','Analyze-Server15LearnedReadout.py',
            'Analyze-Server15NetworkArchive.py','Analyze-Server15NativeReadout.py','Analyze-Server15AxoneNativeProbe.py',
            'Seal-Server15Attempt.py','generate_threshold_calibration_contract.py'))})
    if version>=3:
        files=sorted({path.replace('unified-validation-dependencies-v1.json','unified-validation-dependencies-v2.json') for path in files} |
                     {'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15CorrectedEngineeringStages.ps1'})
    value={'kind':'axone_threshold_calibration_contract','schema_version':1,'protocol_id':f'P6-threshold-calibration-v{version}',
        'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,
        'source_records':[record(path) for path in files],'new_calibration_cases':5,'regression_cases':58,'cases':cases,
        'inherited_inventory_only':{'workspace_path':inherited_path,'sha256':hashlib.sha256((ROOT/inherited_path).read_bytes()).hexdigest()},
        'physical_fixture':old['training'],
        'shared_algorithms':{'proposal':'nonspiking-native-ltz-bracket-v2','criterion':'post-anchor-target-whole-window-foil-v1',
            'proposal_function':'ProposeNativeThreshold','assessment_function':'AssessNativeThresholdResponses',
            'decision_signal':'Actual LTZone.Potential, after optional LT integration/stabilization.',
            'raw_input':'GetNeuralPotential() is recorded separately and is not substituted for the threshold decision signal.',
            'spikes':'Actual generator and LTZone.OutputPulseTimes histories, actual LTZone.Output, not inferred analogue crossings.'},
        'calibration':{'target_isi_s':[.01,.08],'foil_isi_s':[[.01,.04],[.01,.12]],
            'source_labels':'External evaluation metadata only; source MatrixClasses is unchanged and does not encode the foil label.',
            'response_window':{'anchor':'last_stimulus','begin_offset_s':0.,'end_offset_s':None,'reject_target_outside_window':True},
            'criterion':'At least one actual target spike after the last actual source event, no target spike before it, no foil spike in the whole window. Multiple inside target spikes are retained and are not described as exactly one spike.',
            'initial_threshold':1.,'minimum_threshold':1e-9,'maximum_threshold':1.,
            'sequence':'Complete nonspiking target/foil characterization -> shared measured proposal -> actual candidate matrix -> separate fresh full confirmation matrix.',
            'windows_per_complete_matrix':3,'confirmed_presentations':9,'maximum_presentations':32,
            'budget':'Reserve BOTH complete candidate and fresh confirmation matrices before changing Threshold; counts are separate from training.',
            'edit_scope':'Only Neuron.LTZone.Threshold; full axonal identity and every other receiving parameter/binding remain fixed.',
            'clock':'Reset all physics before each window; do not rewind the absolute model clock inside a calibration matrix.',
            'source_restoration':'After measurement, external coordinator restores the target pattern and explicitly resets the root before export. Restoration is not an uncounted evaluation.'},
        'controls':{'no_gap_threshold_bounds':[1.,1.],'no_gap_expected_presentations':3,
            'insufficient_complete_group_budget':3,'unrelated_edit':'Neuron.Dendrite1_1.ExcSynapse1.Resistance -> 43e6 before characterization',
            'integrated_receiver':'Separate explicitly declared engineering case replaces only the receiving LT zone before training with NPLTZone, retaining channel grouping/averaging, Threshold=1, ThresholdOff=0, integration/stabilization enabled, tau=1.44 ms, pulse amplitude=1 and width=1 ms.',
            'default_receiver':'The preceding four cases retain the earlier NPulseLTZoneThreshold receiving profile, where the two potentials coincide.'},
        'independent_engineering_test':{'target_isi_s':[.01,.08],'foil_isi_s':[[.01,.06],[.01,.10]],
            'negative_hashes_disjoint_from_calibration':True,'threshold_and_physics_frozen':True,
            'same_storage_replay':'Export the calibrated physical graph, destroy/import into a cold root, replay the same three-pattern matrix from clock zero and compare every CSV byte and all pooled counts.',
            'all_TN_required_for_native_replay_check':False,
            'scope':'Two new M=2 foil spacings are an engineering control, not the main M=4 same-boundary 256-negative Test or statistical sensitivity estimate.'},
        'capture':{'directory':'AxoneManagedTraining/<new fixture>','calibration':'calibration.json, complete raw calibration-probe CSV/JSON and shared native recognition observations with actual histories.',
            'columns':['tick','time','source','path1','path2','soma1','soma2','lt_input','lt_decision','lt_output','neuron_output'],
            'replay':'Original trained archive, calibrated archive, independent live/reimported matrices, shared assessments and byte-hash lineage.'},
        'independent_analysis':{'calibration_windows':24,'heldout_replay_windows':6,'independently_audited_training_attempts':5,
            'proposal':'Recompute the binary64 bracket from every actual comparator frame and actual response anchors.',
            'spikes':'Reconstruct stimulus/spike histories from all frames, cross-check raw outputs and recalculate every native assessment.',
            'edit_scope':'Compare complete typed snapshots; only Threshold may differ. The foreign-synapse negative control has full typed before/after snapshots.',
            'corruption_controls':'Four independently re-signed or primary-data mutations must be rejected after the positive audit.',
            'regressions':'Separate existing learned-readout, network-archive, passive-readout and probe analyses on the same complete 63-case gate.',
            'figures':'Full and zoomed actual input/comparator/spike traces must be generated and all PNGs actually reviewed before scientific figure acceptance.'},
        'maximum_wall_seconds':7200,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':768*1024**2,
        'native_execution_performed':False,'scientific_result':None,
        'limitations':['Threshold changes alter feedback dynamics; the analogue proposal is not a separability proof. Actual candidate and fresh confirmation decide acceptance.',
            'NoMeasuredGap, CandidateRejected, ConfirmationFailed, BudgetExhausted and invalid observations are separate outcomes.',
            'A calibrated receiver has a new physical identity. The historical training certificate and IsTrained state are not transferred.',
            'Failure retains the last actual candidate threshold as a documented diagnostic model; no silent rollback or calibrated label is issued.',
            'Main M=4 calibration, common corpora for all learners, full independent Test/P7/P8 and final clean replay remain open.']}
    target=ROOT/f'{BASE}/P6-threshold-calibration-v{version}.json';payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('publish a new threshold calibration protocol')
    target.write_bytes(payload);print(json.dumps({'source_native_cases':63,'model_execution_performed':False}))

if __name__=='__main__':main()
