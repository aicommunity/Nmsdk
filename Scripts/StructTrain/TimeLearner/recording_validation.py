"""Reproducible technical recording checks, separate from native acceptance."""
import argparse
import hashlib
import io
import json
import platform
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

MODULES = ('test_recorded_archive_inventory','test_contained_scheduling','test_recording_diagnostics','test_recording_foundation','test_recording_session','test_recording_conversion',
           'test_recorded_observations','test_model_transport','test_recording_recognition_conversion',
           'test_recording_export','test_recording_audit','test_recording_index','test_streaming_probe','test_recording_run','test_recording_histories','test_recording_members','test_artifact_ref','test_artifact_context','test_recording_materialize','test_recording_probe_index','test_recording_readouts','test_recording_probe_primary','test_packed_model_transport','test_recording_storage_stats','test_recording_performance')
CPP_TESTS = frozenset(('recording_model_store','recording_contract','recording_file_exclusivity',
    'recording_faults','recording_addressed_diagnostics','recording_semantic_session','recording_tiled_matrix','recording_recognition_reader','recording_artifacts','recording_semantic_reader','recording_interleaved_streams','recording_model_revisions'))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--ctest-junit',type=Path,required=True)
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
    cpp_ok=len(cpp)==len(CPP_TESTS) and {r['id'] for r in cpp}==CPP_TESTS and all(
        r['status']=='run' and not r['failures'] and not r['errors'] and not r['skipped'] for r in cpp)
    build=args.ctest_junit.resolve(strict=True).parent
    binaries=[]
    for name in ('recording_contract','recording_model_store','recording_recognition_reader'):
        candidates=[p for p in (build/name,build/(name+'.exe'),build/'Release'/(name+'.exe')) if p.is_file()]
        if len(candidates)!=1:
            raise RuntimeError('recording_validation_binary_missing_or_ambiguous:'+name)
        binary=candidates[0]
        binaries.append(dict(name=name,bytes=binary.stat().st_size,sha256=hashlib.sha256(binary.read_bytes()).hexdigest()))
    root=Path(__file__).resolve().parents[3]
    cpp_sources=list((root/'Rdk/Core/Utilities/Recording').glob('*'))
    cpp_sources+=list((root/'Rdk/Tests/Recording').glob('*.cpp'))
    cpp_sources+=list((root/'App/NeuroModelerConsole').glob('TimeLearner*.h'))
    cpp_sources+=list((root/'App/NeuroModelerConsole').glob('TimeLearner*.cpp'))
    cpp_sources += [root/name for name in (
        'Libraries/Rdk-BasicLib/Core/UStatistic.cpp','Libraries/Rdk-BasicLib/Core/UStatistic.h',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/CanonicalModelData.cpp',
        'Libraries/Nmsdk-PulseLib/Core/TimeLearner/StrictNativeJson.cpp')]
    cpp_sources += [root/'Libraries/Nmsdk-PulseLib/Core/TimeLearner'/name for name in (
        'ModelIdentity.h','ModelIdentity.cpp','NativeRecognitionTrial.h','NativeRecognitionTrial.cpp',
        'NativeRecognitionObservationValidation.cpp','NativeCalibrationAssessment.cpp',
        'NativeCalibrationProposal.cpp','NativeCalibratedState.cpp')]
    from .validation import package_fingerprint
    report=dict(kind='nmsdk_recording_technical_validation',schema_version=1,
        platform=platform.platform(),python_version=platform.python_version(),contract_binaries=binaries,
        python_package_fingerprint=package_fingerprint(),
        cpp_sources=[dict(path=p.relative_to(root).as_posix(),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in sorted(cpp_sources) if p.is_file()],
        python=dict(test_ids=names,testsRun=result.testsRun,skipped=[(t.id(),reason) for t,reason in result.skipped],
                    failures=[(t.id(),reason) for t,reason in result.failures],errors=[(t.id(),reason) for t,reason in result.errors]),
        cpp=dict(test_ids=cpp,testsRun=len(cpp),junit_sha256=hashlib.sha256(raw).hexdigest()),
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
