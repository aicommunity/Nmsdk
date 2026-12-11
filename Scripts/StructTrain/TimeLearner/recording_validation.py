"""Reproducible technical recording checks, separate from native acceptance."""
import argparse
import hashlib
import io
import json
import platform
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

MODULES = ('test_recording_primary_cases','test_recorded_archive_inventory','test_contained_scheduling','test_recording_diagnostics','test_recording_foundation','test_recording_session','test_recording_conversion',
           'test_recorded_observations','test_recognition_content_identity','test_recording_proofs','test_recording_calibration','test_recording_peaks','test_recording_source_jobs','test_model_transport','test_recording_recognition_conversion',
           'test_recording_export','test_recording_audit','test_recording_index','test_streaming_probe','test_recording_run','test_recording_histories','test_recording_members','test_artifact_ref','test_artifact_context','test_recording_materialize','test_recording_probe_index','test_recording_readouts','test_recording_probe_primary','test_packed_model_transport','test_recording_storage_stats','test_recording_performance')
CPP_TESTS = frozenset(('recording_model_store','recording_contract','recording_file_exclusivity',
    'recording_faults','recording_addressed_diagnostics','recording_semantic_session','recording_tiled_matrix','recording_recognition_reader','recording_artifacts','recording_semantic_reader','recording_interleaved_streams','recording_model_revisions'))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--ctest-junit',type=Path,required=True)
    parser.add_argument('--cpp-profile',choices=('legacy12','portable13'),default='legacy12')
    parser.add_argument('--contract-build',type=Path,
                        help='Explicit read-only binary directory; defaults to the JUnit parent')
    parser.add_argument('--cpp-source-root',type=Path,
                        help='Frozen C++ source tree when the Python controller is a separate projection')
    args=parser.parse_args(argv)
    suite=unittest.defaultTestLoader.loadTestsFromNames([
        'Scripts.StructTrain.TimeLearner.tests.'+name for name in MODULES])
    def ids(suite):
        for item in suite:
            if isinstance(item,unittest.TestSuite):
                yield from ids(item)
            else:
                yield item.id()
    names=list(ids(suite));log=io.StringIO()
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    raw=args.ctest_junit.read_bytes();xml=ET.fromstring(raw)
    cpp=[dict(id=t.attrib['name'],status=t.attrib.get('status'),
              failures=[x.text for x in t.findall('failure')],errors=[x.text for x in t.findall('error')],
              skipped=[x.text for x in t.findall('skipped')]) for t in xml.iter('testcase')]
    expected_cpp=CPP_TESTS | ({'recording_compact_matrix'} if args.cpp_profile=='portable13' else set())
    cpp_ok=len(cpp)==len(expected_cpp) and {r['id'] for r in cpp}==expected_cpp and all(
        r['status']=='run' and not r['failures'] and not r['errors'] and not r['skipped'] for r in cpp)
    build=args.contract_build.resolve(strict=True) if args.contract_build else args.ctest_junit.resolve(strict=True).parent
    binaries=[]
    binary_names=('recording_contract','recording_model_store','recording_recognition_reader')
    if args.cpp_profile=='portable13':binary_names+=('recording_compact_matrix',)
    for name in binary_names:
        candidates=[p for p in (build/name,build/(name+'.exe'),build/'Release'/(name+'.exe')) if p.is_file()]
        if len(candidates)!=1:
            raise RuntimeError('recording_validation_binary_missing_or_ambiguous:'+name)
        binary=candidates[0]
        binaries.append(dict(name=name,bytes=binary.stat().st_size,sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
    root=args.cpp_source_root.resolve(strict=True) if args.cpp_source_root else Path(__file__).resolve().parents[3]
    cpp_sources=list((root/'Rdk/Core/Utilities/Recording').glob('*'))
    cpp_sources+=list((root/'Rdk/Tests/Recording').glob('*.cpp'))
    cpp_sources+=list((root/'App/NeuroModelerConsole').glob('TimeLearner*.h'))
    cpp_sources+=list((root/'App/NeuroModelerConsole').glob('TimeLearner*.cpp'))
    cpp_sources += [root/'App/NeuroModelerConsole'/name for name in (
        'RecordingEventHistories.h','RecordingRawContextStorage.h','SessionRecognitionProofs.h','RecordedRecognitionProofInput.h')]
    cpp_sources += [root/name for name in (
        'Libraries/Rdk-BasicLib/Core/UStatistic.cpp','Libraries/Rdk-BasicLib/Core/UStatistic.h',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/CanonicalModelData.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/StrictNativeJson.cpp')]
    cpp_sources += [root/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'/name for name in (
        'ModelIdentity.h','ModelIdentity.cpp','NativeRecognitionTrial.h','NativeRecognitionTrial.cpp','NativeRecognitionTrialCodec.cpp',
        'NativeRecognitionObservationValidation.cpp','NativeCalibrationAssessment.cpp',
        'NativeCalibrationProposal.cpp','NativeCalibratedState.cpp')]
    if args.cpp_profile=='portable13':
        required=[root/'Rdk/Core/Utilities/Recording/DiskRecordMap.h',
                  root/'Rdk/Tests/Recording/CMakeLists.txt',
                  root/'Rdk/Tests/Recording/compact_matrix_contract.cpp']
        required += [root/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'/name for name in (
            'NativeRecognitionContentIdentity.h','NativeRecognitionRawContext.h','NativeRecognitionProofResolver.h',
            'NativeCalibratedState.h','NativeRecognitionState.h','NativeRecognitionState.cpp',
            'NativeRecognitionOwner.h','NativeRecognitionTransactionScope.h',
            'NativeThresholdCalibrationTransaction.h','NativePostTuneTransaction.h')]
        missing=[str(p) for p in required if not p.is_file()]
        if missing:raise RuntimeError('recording_validation_source_incomplete:'+','.join(missing))
        cpp_sources+=required
    from .validation import package_fingerprint
    report=dict(kind='nmsdk_recording_technical_validation',schema_version=1,
        platform=platform.platform(),python_version=platform.python_version(),contract_binaries=binaries,
        python_package_fingerprint=package_fingerprint(),
        cpp_source_root=str(root),
        cpp_sources=[dict(path=p.relative_to(root).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in sorted(set(cpp_sources)) if p.is_file()],
        python=dict(test_ids=names,testsRun=result.testsRun,skipped=[(t.id(),reason) for t,reason in result.skipped],
                    failures=[(t.id(),reason) for t,reason in result.failures],errors=[(t.id(),reason) for t,reason in result.errors]),
        cpp=dict(profile=args.cpp_profile,test_ids=cpp,testsRun=len(cpp),junit_sha256=hashlib.sha256(raw).hexdigest()),
        passed=result.wasSuccessful() and not result.skipped and cpp_ok,
        native_regression_acceptance=False,scientific_verdict=None,
        code=[dict(path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
              for p in sorted(Path(__file__).parent.glob('recording*.py'))])
    with args.output.open('x',encoding='utf-8') as output:
        json.dump(report,output,ensure_ascii=False,indent=2);output.write('\n')
    print(log.getvalue(),end='');print('C++ tests:',len(cpp),'passed:',cpp_ok)
    return 0 if report['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
