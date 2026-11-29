"""Generate source declarations for the corrected input corpus and four receiver references."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'

def main():
    manifest=json.loads((ROOT/BASE/'P6/common-inputs-v1/manifest.json').read_bytes())
    files=[r['workspace_path'] for r in manifest['files']]
    files += [BASE+'/P6/common-inputs-v1/manifest.json',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneCommonInputCorpus.cpp',
        'Tests/Integration/Libraries/Test_PulseLib_AxoneReceiverKernel.cpp',
        'Tests/Integration/Libraries/CMakeLists.txt',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_common_input_corpus.py',
        'Scripts/StructTrain/AxoneTimeLearner/generate_common_conditions_contract.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CommonInputCorpus.py',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15ReceiverKernel.py',
        'Scripts/StructTrain/AxoneTimeLearner/Validate-Server15CommonConditions.ps1',
        'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15NativeProbeCost.py',
        'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py',
        'Docs/StructTrain/AxoneTimeLearner/CommonInputCorpusProtocol.ru.md',
        'Docs/StructTrain/AxoneTimeLearner/CommonInputHistoryFailure-20261129.ru.md',
        'Docs/StructTrain/AxoneTimeLearner/ReceiverKernelProtocol.ru.md',
        'Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.cpp',
        'Libraries/Nmsdk-PulseLib/Core/NDatasetBase.cpp',
        'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeModelBuilder.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/StorageProfiles.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/MeasuredResponse.cpp']
    records=[]
    for name in files:
        raw=(ROOT/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),
            'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    source_ids=[f'P4P6Input/AxoneCommonInputSource.ReadsEveryDeclaredFrontWithResetAndMonotonicClocks/span{span}_{policy}'
        for span in (25,50,100,200,480) for policy in ('rewind','monotonic')]
    kernel_ids=[f'P3Kernel/AxoneReceiverKernel.MeasuresCommonShortPathBeforeAnyDelaySearch/{topology}_{capacity}'
        for topology in ('independent','branch') for capacity in ('c1000pf','c25pf')]
    value={'kind':'axone_common_conditions_contract','schema_version':1,'protocol_id':'P3-P6-common-conditions-v1',
        'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','source_records':records,
        'expected_test_ids':source_ids+kernel_ids,'source_readback_cases':10,'receiver_reference_cases':4,
        'declared_source_windows':2800,'unique_test_foils':1280,'unique_calibration_foils':80,
        'source_corpus_version':'common-inputs-v1','previous_failed_contract':'P4-P6-common-inputs-v1',
        'receiver_reference':{'frequency_hz':20000,'last_tick':8000,'pulse_width_s':.001,
            'source_first_isi_s':.01,'threshold':1.,'capacities_f':[1e-9,25e-12],
            'synchronization_tolerance_rule':'max(2dt,0.05*measured_soma_FWHM)',
            'response_units':'model SI units; calibration to physical voltage unverified'},
        'training':False,'classification_evaluated':False,'scientific_result':None,
        'native_execution_performed':False,'maximum_wall_seconds':3600,'maximum_memory_bytes':2147483648,
        'maximum_expected_primary_bytes':1073741824,'actual_source_identity_required':True}
    path=ROOT/BASE/'protocols/P3-P6-common-conditions-v1.json'
    raw=(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()
    if path.exists() and path.read_bytes().replace(b'\r\n',b'\n')!=raw:
        raise FileExistsError('freeze a new common conditions contract version')
    path.write_bytes(raw)
    print(json.dumps({'native_cases':14,'source_windows':2800,'receiver_references':4,'models_executed':False}))

if __name__=='__main__':main()
