"""Declare independent candidate-environment checks, without running a model."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket

OUTPUT='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-sandbox-v1.json'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
CODE=[CPP,'CMakeLists.txt','Libraries/Nmsdk-PulseLib/CMakeLists.txt',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSandbox.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSandbox.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeCalculationPolicy.h',
    'Rdk/Core/Engine/UEnvironment.h','Rdk/Core/Engine/UEnvironment.cpp',
    'Rdk/Core/Engine/UModule.h','Rdk/Core/Engine/UModule.cpp',
    'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py']


def need(value,reason):
    if not value:raise ValueError(reason)


def generate(source,output):
    cpp=(source/CPP).read_text(encoding='utf-8');names=re.findall(r'TEST_F\(AxoneArborSandboxCheck,\s*(\w+)\)',cpp)
    need(len(names)==len(set(names))==12,'sandbox_actual_cpp_inventory')
    need(all('Replays'+name+'ReceiverWithoutMovingTheWorkingClock' in names or
        'Replays'+name+'ReceiversWithoutMovingTheWorkingClock' in names for name in ('One','Two','Four','Eight','Sixteen')),
        'sandbox_scaling_cases_missing')
    records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    value={'kind':'axone_arbor_sandbox_contract','schema_version':1,'protocol_id':'P8-arbor-sandbox-v1',
        'test_target':'Test_PulseLib_StorageComponents','runtime_execution_allowed':True,
        'expected_test_ids':['AxoneArborSandboxCheck.'+name for name in names],'source_records':records,
        'maximum_wall_seconds':1800,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':536870912,
        'native_execution_performed':False,'scientific_result':None,'training_performed':False,'classification_evaluated':False,
        'full_P8_completed':False,'source_pattern_scope':'Engineering M=2; full M=4 studies remain separate.',
        'scope':'Private environment and clock, all-recipient replay, working replay without another Reset, parameter isolation, lifecycle and bounded explicit stepping.',
        'remaining_before_scientific_use':['Compile and pass all 12 full native fixtures with captured closed process evidence.',
            'Independently compare every private and working replay sample.',
            'Integrate actual dependency discovery and exclusive delay authority with shared-edit commit/rollback.',
            'Execute full M=4 multiple-recipient experiments on the five common input corpora.']}
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();path=output/OUTPUT
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():need(path.read_bytes()==raw,'sandbox_frozen_contract_changed')
    else:path.write_bytes(raw)
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','sandbox_generation_requires_server15')
    raw=generate(a.source_root,a.output_root);print(json.dumps({'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'models_executed':False}))


if __name__=='__main__':main()
