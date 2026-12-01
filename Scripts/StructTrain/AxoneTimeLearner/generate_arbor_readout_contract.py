"""Declare joint readout and integrated P8 engineering fixtures, without models."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/'
OUTPUT=BASE+'P8-arbor-readout-v1.json'
FOUNDATIONS_OUTPUT=BASE+'P8-arbor-foundations-v1.json'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
TRAINER_CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneTimeLearner.cpp'
LOCAL_CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneLocalTraining.cpp'
CODE=[CPP,TRAINER_CPP,LOCAL_CPP,'CMakeLists.txt','Libraries/Nmsdk-PulseLib/CMakeLists.txt',
    'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.h',
    'Libraries/Nmsdk-PulseLib/Core/NNeuronAxoneTimeLearner.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborReadout.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborReadout.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSandbox.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborSandbox.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneTreeDependencies.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneTreeDependencies.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneDelayAuthority.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneDelayAuthority.cpp',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneTreeChain.h','Libraries/Nmsdk-PulseLib/Core/NAxoneTreeChain.cpp',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneChain.h','Libraries/Nmsdk-PulseLib/Core/NAxoneChain.cpp',
    'Libraries/Nmsdk-PulseLib/Core/NAxoneChainAndDelay.h','Libraries/Nmsdk-PulseLib/Core/NAxoneChainAndDelay.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeCalculationPolicy.h',
    'Rdk/Core/Engine/UEnvironment.h','Rdk/Core/Engine/UEnvironment.cpp',
    'Rdk/Core/Engine/UModule.h','Rdk/Core/Engine/UModule.cpp',
    'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py']


def need(value,reason):
    if not value:raise ValueError(reason)


def inventory(source):
    text=(source/CPP).read_text(encoding='utf-8');groups={}
    for fixture,count in [('AxoneDependencyCheck',13),('AxoneArborArchiveCheck',13),
            ('AxoneArborSandboxCheck',12),('AxoneArborReadoutCheck',17)]:
        names=re.findall(r'TEST_F\('+fixture+r',\s*(\w+)\)',text)
        need(len(names)==len(set(names))==count,'arbor_actual_cpp_inventory_'+fixture)
        groups[fixture]=[fixture+'.'+name for name in names]
    names=re.findall(r'TEST_F\(AxoneTimeLearner,\s*(\w+)\)',(source/TRAINER_CPP).read_text(encoding='utf-8'))
    need(len(names)==len(set(names))==21 and sum(name.startswith('SharedAuthority') for name in names)==8,'arbor_authority_inventory')
    groups['AxoneTimeLearner']=['AxoneTimeLearner.'+name for name in names]
    interop='LocalAndTerminalControllersUseTheSameExclusiveLeaseRegistry'
    need(interop in re.findall(r'TEST_F\(AxoneLocalPhysicalCheck,\s*(\w+)\)',(source/LOCAL_CPP).read_text(encoding='utf-8')),'arbor_interop_missing')
    groups['AxoneLocalPhysicalCheck']=['AxoneLocalPhysicalCheck.'+interop]
    return groups


def generate(source,output):
    groups=inventory(source);records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    values=[]
    for name,kind,protocol,ids in [(OUTPUT,'axone_arbor_readout_contract','P8-arbor-readout-v1',groups['AxoneArborReadoutCheck']),
            (FOUNDATIONS_OUTPUT,'axone_arbor_foundations_contract','P8-arbor-foundations-v1',[name for names in groups.values() for name in names])]:
        value={'kind':kind,'schema_version':1,'protocol_id':protocol,'test_target':'Test_PulseLib_StorageComponents',
            'runtime_execution_allowed':True,'expected_test_ids':ids,'source_records':records,
            'maximum_wall_seconds':3600,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':1073741824,
            'native_execution_performed':False,'scientific_result':None,'classification_evaluated':False,'full_P8_completed':False,
            'source_pattern_scope':'Joint windows use engineering M=2. The single-controller regression retains its original inputs. Full five-span M=4 studies remain separate.',
            'scope':'Joint passive all-recipient readout; integrated contract also rechecks actual dependencies, whole-arbor archive, private candidate environment and common delay authority against these same source hashes.',
            'remaining_before_scientific_use':['Compile and execute every declared full native fixture with a closed Windows Job.',
                'Independently audit all complete and rejected observations and private/working replay traces.',
                'Repeat the accepted nine-window M=4 regression on this SDK without changing its baseline.',
                'Implement and verify actual attachment and shared-edit commit/rollback before full P8 experiments.']}
        raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();path=output/name
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():need(path.read_bytes()==raw,'arbor_frozen_contract_changed')
        else:path.write_bytes(raw)
        values.append(raw)
    need(len(json.loads(values[1])['expected_test_ids'])==77,'arbor_integrated_case_count')
    return values


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','arbor_generation_requires_server15')
    values=generate(a.source_root,a.output_root);print(json.dumps({'contracts':len(values),'models_executed':False}))


if __name__=='__main__':main()
