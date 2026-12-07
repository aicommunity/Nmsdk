from pathlib import Path
import json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');sdk=b/'source-physical-threshold-DATA3-sdk43-win-dg21';sys.path.insert(0,str(sdk));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.collector_provenance import _literal_cases
from Scripts.StructTrain.TimeLearner.runtime import file_record,source_closure
try:
    request=json.loads((b/'controls/dimension-lifecycle-native-dn22/request.json').read_bytes())
    source=sdk/'Tests/Integration/Libraries/Test_PulseLib_NativeModelEditor.cpp'
    cases,detail=_literal_cases(source.read_bytes(),request['native_suites']+['NativeLearnedState','NativeRecognitionOwner','NativeRecognitionState'])
    selected=sorted(name for name in cases if name.split('.')[0]in request['native_suites'])
    print(json.dumps(dict(native_cpp=file_record(source),source_closure=source_closure(sdk),
        request_suites=request['native_suites'],selected_count=len(selected),selected_tests=selected,
        additional_missing=sorted(set(request['additional_tests'])-set(cases)),
        additional_found=sorted(set(request['additional_tests'])&set(cases)),
        available_dimension_names=[name for name in cases if any(s in name for s in ('Single','OneInput','Six'))],
        declaration_failed_before_native_execution=not(b/'jobs/native-dimension-lifecycle-closure-dn22').exists(),
        scientific_verdict=None)))
except BaseException as error:print(json.dumps(dict(operation_error=str(error),traceback=traceback.format_exc())))
