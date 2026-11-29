"""Freeze source declarations for one complete canonical M4 study and one existing builder smoke."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
def main():
    condition=BASE+'/P6/canonical-pilot-v1/span25_c25pf_ns_b128.json'
    files=[condition,BASE+'/P6/common-inputs-v1/span25_f20000.json',
        BASE+'/P2/historical-patterns/span25ms.json',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneManagedPilot.cpp',
        'Tests/Integration/Support/AxoneStudyArtifacts.h','Tests/Integration/Libraries/CMakeLists.txt',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15BoundedStudy.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15CanonicalStudy.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Prepare-Server15CanonicalPilot.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_canonical_pilot_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalTraining.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
        'Scripts/StructTrain/TimeLearner/native_evidence.py',
        'Docs/StructTrain/AxoneTimeLearner/CanonicalPilotProtocol.ru.md',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNativeModelBuilder.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneManagedTraining.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneThresholdCalibration.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNativeReadout.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneRecognitionCapture.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeCalibrationProposal.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeCalibrationAssessment.cpp',
        'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp']
    records=[]
    for name in files:
        raw=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    value={'kind':'axone_canonical_pilot_contract','schema_version':1,'protocol_id':'P4-P6-canonical-pilot-v1',
        'status':'declared_before_scientific_execution','condition_workspace_path':condition,'source_records':records,
        'test_target':'Test_PulseLib_StorageComponents','expected_test_ids':[
            'AxoneManagedBuilderCheck.ConnectsEntireBanksAndKeepsTheNetworkOwnedGraphAcrossReset',
            'AxoneCanonicalStudy.TrainArchiveCalibrateAndEvaluateSpan25C25pfNs128'],
        'native_engineering_cases':1,'independent_initial_trainings':1,'maximum_training_presentations':128,
        'maximum_calibration_presentations':51,'independent_test_windows':257,'historical_matrix_windows':8,
        'fresh_cold_target_replay_windows':1,'maximum_wall_seconds':14400,'maximum_memory_bytes':4294967296,
        'maximum_expected_primary_bytes':4*1024**3,'scientific_result':None,'models_executed_by_generator':False,
        'full_matrix_P4_P6_complete':False,'target_variability_evaluated':False}
    path=ROOT/BASE/'protocols/P4-P6-canonical-pilot-v1.json';raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:raise FileExistsError('new canonical contract version required')
    path.write_bytes(raw);print(json.dumps({'declared_initial_trainings':1,'models_executed':False}))
if __name__=='__main__':main()
