"""CPP51 admission for the compiled retained-window recorder, without Calculate."""
from copy import deepcopy
import hashlib,json,re
from pathlib import Path
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PARENT=BASE+'protocols/P6-main-peer-host-admission-v1.json'
ADMISSION=BASE+'protocols/P6-retained-main-continuation-admission-v1.json'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
UNIT='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
CHECKS='Tests/Integration/Support/AxoneRetainedEvaluationChecks.inc'
CPP=[UNIT,'Tests/Integration/Support/AxoneRetainedMainEvaluation.inc',
    'Tests/Integration/Support/AxoneRetainedEvaluationPlan.h',CHECKS]
OWN=CPP+[SCRIPTS+'generate_retained_main_continuation.py',SCRIPTS+'retained_main_contract.py',
    SCRIPTS+'Run-Server15NativeGate.py',SCRIPTS+'Run-Server15RetainedMainBuild.py',SCRIPTS+'Seal-Server15Attempt.py',
    'Docs/StructTrain/AxoneTimeLearner/RetainedMainContinuation-20261205.ru.md']

def need(v,reason):
    if not v:raise ValueError('retained_main_contract_'+reason)
def record(name,raw):
    raw=raw.replace(b'\r\n',b'\n');return dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
def admission(source,reader=None):
    source=Path(source);blob=reader or (lambda name:(source/name).read_bytes());parent=json.loads(blob(PARENT))
    need(parent['kind']=='axone_main_peer_host_admission_contract' and len(parent['expected_test_ids'])==33 and
        parent['model_calculate_called_by_tests']is False,'parent_cpp33')
    names=re.findall(rb'TEST\(AxoneRetainedEvaluationPlan,\s*(\w+)\)',blob(CHECKS))
    need(len(names)==len(set(names))==18,'eighteen_actual_cpp_checks')
    tests=parent['expected_test_ids']+['AxoneRetainedEvaluationPlan.'+n.decode()for n in names]
    need(len(tests)==len(set(tests))==51,'cpp51')
    index_name=BASE+'P6/retained-main-continuation-v1/index.json';index=json.loads(blob(index_name))
    need(index['condition_count']==10 and index['total_new_presentations']==547 and len(index['configurations'])==10,'ten_real_tail_declarations')
    all_names={r['workspace_path']for r in parent['source_records']}|set(OWN)|{index_name}
    for r in index['configurations']:
        raw=blob(r['workspace_path']).replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],'tail_configuration_hash')
        all_names.add(r['workspace_path'])
    value=deepcopy(parent)
    value.update(kind='axone_retained_main_continuation_admission_contract',protocol_id='P6-retained-main-continuation-admission-v1',
        expected_test_ids=tests,source_records=[record(n,blob(n))for n in sorted(all_names)],
        maximum_wall_seconds=1800,maximum_memory_bytes=1024**3,model_calculate_called_by_tests=False,
        original_native_provenance_unknown=True,original_training_or_calibration_repeated=False,
        scientific_continuation_admitted_by_these_checks=False,retained_continuation_cpp_files=CPP,
        native_cold_import_and_all_samples_still_required=True,old_executable_admission_transferred=False)
    value.pop('allowed_host_cpp_delta',None)
    return value
def validate(value,source,reader=None):need(value==admission(source,reader),'source_or_declaration_changed')
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
