"""Declare an OS-host admission delta; never transfer old executable admission."""
from copy import deepcopy
import hashlib,json,re
from pathlib import Path
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
REFERENCE='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e'
ORIGINAL_MAIN=BASE+'protocols/P6-main-axone-evaluation-v3.json'
CONTROL=BASE+'protocols/P5-local-m4-observer-control-v3.json'
MAIN=BASE+'protocols/P6-main-peer-evaluation-v1.json'
ADMISSION=BASE+'protocols/P6-main-peer-host-admission-v1.json'
HOST='Tests/Integration/Support/AxoneMainEvaluationHost.h'
CHECKS='Tests/Integration/Support/AxoneMainHostAdmissionChecks.inc'
BODY='Tests/Integration/Support/AxoneMainEvaluation.inc'
UNIT='Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp'
CPP=[BODY,UNIT,HOST,CHECKS]
HOST_TESTS=['AllowsArchiveAuthority','AllowsMinipc','AllowsRyzenPeer','RejectsUndeclaredNode','RejectsEmptyHost',
    'RejectsForeignPrefixOrSuffix','EnvironmentCannotReplaceActualHost','ActualProcessRunsOnDeclaredOperatingSystemHost']
OWN=[HOST,CHECKS,SCRIPTS+'main_peer_host_contract.py',SCRIPTS+'Prepare-Server15MainPeerHostSource.py',
    SCRIPTS+'Run-Server15MainPeerHostBuild.py',SCRIPTS+'Run-Server15NativeGate.py',
    'Docs/StructTrain/AxoneTimeLearner/PeerMainHostAdmission-20261205.ru.md']

def need(v,reason):
    if not v:raise ValueError('main_peer_host_'+reason)
def canonical(raw):return raw.replace(b'\r\n',b'\n')
def record(name,raw):
    raw=canonical(raw);return dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest())
def cpp_equivalence(blob,original,changed,modules,reference_modules):
    need(modules==reference_modules,'production_library_changed')
    compiled=[n for n in changed if n.lower().endswith(('.cpp','.h','.hpp','.c','.cc','.inc','.cmake'))or n.rsplit('/',1)[-1]=='CMakeLists.txt']
    need(set(compiled)==set(CPP),'unexpected_compiled_delta')
    old=canonical(original(BODY));guard=b'Need(std::getenv("COMPUTERNAME") && std::string(std::getenv("COMPUTERNAME"))=="AQUA3060","main_eval_server15_required");'
    need(old.count(guard)==1,'historical_host_guard')
    expected=old.replace(guard,b'NmsdkTests::RequireAxoneMainEvaluationHost();').replace(
        b'#include "AxoneMainRecoveredEvaluation.h"',b'#include "AxoneMainRecoveredEvaluation.h"\n#include "AxoneMainEvaluationHost.h"')
    need(canonical(blob(BODY))==expected,'scientific_evaluation_body_changed')
    old=canonical(original(UNIT));anchor=b'#include "../Support/AxoneMainEvaluation.inc"'
    need(old.count(anchor)==1,'historical_translation_unit')
    need(canonical(blob(UNIT))==old.replace(anchor,anchor+b'\n#include "../Support/AxoneMainHostAdmissionChecks.inc"'),'other_translation_unit_change')
    ids=re.findall(rb'TEST\(AxoneMainHostAdmission,\s*(\w+)\)',canonical(blob(CHECKS)))
    need([s.decode()for s in ids]==HOST_TESTS,'eight_real_host_tests')
    return dict(scientific_evaluation_body_unchanged=True,production_libraries_unchanged=True,
        compiled_delta=CPP,host_authority='QSysInfo::machineHostName',environment_spoofing_permitted=False,
        old_executable_admission_transferred=False)

def contracts(blob):
    from Scripts.StructTrain.AxoneTimeLearner.generate_main_axone_evaluation_source import PLAN_TESTS
    original=json.loads(blob(ORIGINAL_MAIN));control=json.loads(blob(CONTROL))
    need(original['kind']=='axone_main_evaluation_contract'and original['protocol_id']=='P6-main-axone-evaluation-v3'and
        len(original['expected_test_ids'])==len(original['bound_condition_ids'])==260,'all_original_conditions')
    need(control['protocol_id']=='P5-local-m4-observer-control-v3','original_physical_control')
    names={r['workspace_path']for r in control['source_records']}|set(OWN)
    refreshed_control=deepcopy(control);refreshed_control['source_records']=[record(n,blob(n))for n in sorted(names)]
    generated={CONTROL:encoded(refreshed_control)}
    def content(name):return generated[name]if name in generated else blob(name)
    names={r['workspace_path']for r in original['source_records']}|set(OWN)
    main=deepcopy(original);main['source_records']=[record(n,content(n))for n in sorted(names)]
    main.update(execution_host_profile='os_host_exact_three_nodes_v1',
        execution_host_authority='QSysInfo::machineHostName',declared_execution_hosts=['AQUA3060','MINIPC','RYZEN7-5825U'],
        scientific_reference_root=REFERENCE,old_executable_admission_transferred=False,
        scientific_conditions_modified=False)
    generated[MAIN]=encoded(main)
    records=[record(n,content(n))for n in sorted(names|{MAIN})]
    tests=['P6MainPlan.'+n for n in PLAN_TESTS]+['AxoneMainHostAdmission.'+n for n in HOST_TESTS]
    need(len(tests)==33 and len(set(tests))==33,'full_cpp_inventory')
    host=dict(kind='axone_main_peer_host_admission_contract',schema_version=1,
        protocol_id='P6-main-peer-host-admission-v1',test_target='Test_PulseLib_StorageComponents',
        runtime_execution_allowed=True,model_calculate_called_by_tests=False,
        source_records=records,expected_test_ids=tests,scientific_reference_root=REFERENCE,
        allowed_host_cpp_delta=CPP,production_libraries_must_match_reference=True,
        execution_host_profile='os_host_exact_three_nodes_v1',declared_execution_hosts=['AQUA3060','MINIPC','RYZEN7-5825U'],
        environment_spoofing_permitted=False,old_executable_admission_transferred=False,
        physical_serial_and_ten_worker_requalification_required=True,
        maximum_wall_seconds=1800,maximum_memory_bytes=1024**3,scientific_matrix_executed=False)
    return {CONTROL:refreshed_control,MAIN:main,ADMISSION:host}
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def validate(value,source):
    name={ 'axone_main_peer_host_admission_contract':ADMISSION,'axone_main_evaluation_contract':MAIN }.get(value.get('kind'))
    need(name is not None and value==contracts(lambda n:(Path(source)/n).read_bytes())[name],'declaration_or_source_changed')
