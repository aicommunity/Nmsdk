"""Freeze twenty passive transfer measurements and sixteen observer regression checks."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
def main():
    condition=BASE+'/P3/passive-transfer-v1/references.json'
    files=[condition,
        'Tests/Integration/Libraries/Test_PulseLib_PassiveDendriticTransfer.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_RecognitionSomaLayout.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_PhysicalModelData.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp',
        'Tests/Integration/Support/DendriticStudyCapture.h','Tests/Integration/Support/AxoneStudyArtifacts.h',
        'Tests/Integration/Libraries/CMakeLists.txt',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15BoundedStudy.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15PassiveTransfer.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Prepare-Server15PassiveTransfer.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_passive_transfer_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15PassiveTransfer.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
        'Scripts/StructTrain/AxoneTimeLearner/Plot-Server15PassiveTransfer.py',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
        'Docs/StructTrain/AxoneTimeLearner/PassiveDendriticTransferProtocol.ru.md',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeRecognitionTrial.h',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeRecognitionTrial.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeProbe.h',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeModelBuilder.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp']
    records=[]
    for name in files:
        raw=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    ids=[f'P3Passive/PassiveDendriticTransfer.MeasuresActualDelayAndLossBeforeSelectingLengthBounds/length{length}_{capacity}'
        for capacity in ('c1000pf','c25pf') for length in (1,2,4,8,16,32,64,128,256,512)]
    ids += ['RecognitionSomaLayoutCheck.'+name for name in (
        'RejectsMissingReceivingChannel','RejectsDuplicateReceivingChannel','RejectsReorderedReceivingChannels',
        'RejectsForeignMembrane','KeepsExistingLearnerTopologyContract','RejectsUnknownLayoutBeforeTakingControl',
        'RejectsInputCountDriftBeforeNextCalculation','RejectsTopologyDriftBeforeNextCalculation')]
    ids += ['NativeWallSchedule.'+topology+'Recognition'+location
        for topology in ('Classic','Branch') for location in ('Owner','Generator')]
    ids += ['NativePhysicalModelData.'+topology+'FrozenDataMatchesFullSourceTargetAndFoilWithoutProofAuthority'
        for topology in ('Classic','Branch')]
    ids += ['PassiveTransferFeatureCheck.'+name for name in (
        'RejectsPartialLaterResponseWithResolvedEarlierPeak','RetainsCompleteEarlierPeakWithoutBoundaryClip')]
    value={'kind':'passive_dendritic_transfer_contract','schema_version':1,'protocol_id':'P3-passive-transfer-v5',
        'status':'declared_before_model_execution','condition_workspace_path':condition,'source_records':records,
        'test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'passive_measurement_cases':20,
        'channel_layout_rejections':6,'binding_drift_rejections':2,'existing_learner_regressions':6,
        'nonphysical_feature_boundary_checks':2,'source_windows':20,
        'samples_per_source_window':30001,'source_spikes_per_window':1,'physical_receiving_channels':4,
        'all_observed_channels_required':True,'native_recognition_trial_schema':3,
        'maximum_wall_seconds':21600,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':2*1024**3,
        'training_performed':False,'classification_evaluated':False,'scientific_result':None,'models_executed_by_generator':False,
        'boundary_policy':'complete observations retained; missing or clipped peaks have no inferred delay-map entry',
        'tolerance_policy':'fixed measured short-receiver tolerance; no enlargement using a long cable response'}
    path=ROOT/BASE/'protocols/P3-passive-transfer-v5.json';raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:raise FileExistsError('freeze a new passive transfer contract version')
    path.write_bytes(raw);print(json.dumps({'native_cases':36,'passive_conditions':20,'models_executed':False}))
if __name__=='__main__':main()
