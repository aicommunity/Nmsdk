"""Declare the native common-registry checks before running any P8 model."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket

BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner'
OUTPUT = BASE+'/protocols/P8-shared-delay-authority-v1.json'
CPP = 'Tests/Integration/Libraries/Test_PulseLib_AxoneTimeLearner.cpp'
LOCAL_CPP = 'Tests/Integration/Libraries/Test_PulseLib_AxoneLocalTraining.cpp'
INTEROP = 'AxoneLocalPhysicalCheck.LocalAndTerminalControllersUseTheSameExclusiveLeaseRegistry'
CODE = [CPP, LOCAL_CPP, 'CMakeLists.txt', 'Libraries/Nmsdk-PulseLib/CMakeLists.txt',
    'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.h',
    'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneDelayAuthority.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneDelayAuthority.cpp',
    'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py']


def need(value, reason):
    if not value:
        raise ValueError(reason)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode()


def generate(source, output):
    cpp = (source/CPP).read_text(encoding='utf-8')
    local = (source/LOCAL_CPP).read_text(encoding='utf-8')
    names = re.findall(r'TEST_F\(AxoneTimeLearner,\s*(\w+)\)', cpp)
    need(len(names) == len(set(names)) == 21 and sum(name.startswith('SharedAuthority') for name in names) == 8,
        'P8_authority_trainer_cpp_inventory')
    need(INTEROP.split('.')[1] in re.findall(r'TEST_F\(AxoneLocalPhysicalCheck,\s*(\w+)\)', local), 'P8_local_interop_missing')
    controller = (source/'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp').read_text(encoding='utf-8')
    need('delayLeases' not in controller and 'leaseMutex' not in controller
        and 'AxoneDelayAuthority delayAuthority' in controller
        and 'delayAuthority.TryAcquire(delays)' in controller, 'P8_old_second_registry_or_unconnected_service')
    records = []
    for name in CODE:
        raw = (source/name).read_bytes().replace(b'\r\n', b'\n')
        records.append({'workspace_path': name, 'canonical_lf_bytes': len(raw),
            'canonical_lf_sha256': hashlib.sha256(raw).hexdigest()})
    value = {'kind': 'axone_shared_delay_authority_contract', 'schema_version': 1,
        'protocol_id': 'P8-shared-delay-authority-v1', 'test_target': 'Test_PulseLib_StorageComponents',
        'runtime_execution_allowed': True, 'native_execution_performed': False, 'scientific_result': None,
        'expected_test_ids': ['AxoneTimeLearner.'+name for name in names]+[INTEROP], 'source_records': records,
        'maximum_wall_seconds': 1800, 'maximum_memory_bytes': 4294967296,
        'maximum_expected_primary_bytes': 536870912, 'training_algorithm_changed': False,
        'scope': 'Common delay-permission registry and existing controller/lifecycle regressions; no shared-plasticity or multiple-recipient result.',
        'before_scientific_use': ['Compile and pass all 22 declared native cases with a captured closed Windows Job.',
            'Read every authority report and preserve every negative native outcome.',
            'Recheck the accepted M=4 control against its saved physical traces after this production refactor.',
            'Implement actual dependency discovery, attachment and shared-edit rollback before the full P8 study.']}
    raw = encoded(value)
    path = output/OUTPUT
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        need(path.read_bytes() == raw, 'P8_frozen_authority_contract_changed')
    else:
        path.write_bytes(raw)
    return raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root', type=Path, required=True)
    p.add_argument('--output-root', type=Path, required=True)
    a = p.parse_args()
    need(socket.gethostname().upper() == 'AQUA3060', 'P8_contract_generation_requires_server15')
    raw = generate(a.source_root, a.output_root)
    print(json.dumps({'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'models_executed': False}))


if __name__ == '__main__':
    main()
