"""Declare whole-arbor archive regression fixtures before native execution."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket

OUTPUT='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-archive-v1.json'
CPP='Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp'
CODE=[CPP,'CMakeLists.txt','Libraries/Nmsdk-PulseLib/CMakeLists.txt',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneNetworkArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelIdentity.cpp',
    'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py']


def need(value,reason):
    if not value:raise ValueError(reason)


def generate(source,output):
    cpp=(source/CPP).read_text(encoding='utf-8');names=re.findall(r'TEST_F\(AxoneArborArchiveCheck,\s*(\w+)\)',cpp)
    need(len(names)==len(set(names))==13,'arbor_archive_actual_cpp_inventory')
    need(all('Roundtrips'+name+'Receiver' in names or 'Roundtrips'+name+'Receivers' in names
        for name in ('One','Two','Four','Eight','Sixteen')),'arbor_archive_scaling_cases_missing')
    records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    value={'kind':'axone_arbor_archive_contract','schema_version':1,'protocol_id':'P8-arbor-archive-v1',
        'test_target':'Test_PulseLib_StorageComponents','runtime_execution_allowed':True,
        'expected_test_ids':['AxoneArborArchiveCheck.'+name for name in names],'source_records':records,
        'maximum_wall_seconds':1800,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':536870912,
        'native_execution_performed':False,'scientific_result':None,'training_performed':False,'classification_evaluated':False,
        'full_P8_completed':False,'source_pattern_scope':'Engineering M=2; full M=4 studies remain separate.',
        'scope':'Whole passive network export/import with 1/2/4/8/16 receivers, exact native trace replay, individual overlays, source endpoints and rejected invalid operations.',
        'remaining_before_scientific_use':['Compile and pass all 13 full native fixtures with captured closed process evidence.',
            'Independently verify archives, every replay sample and old single-receiver compatibility.',
            'Verify a fresh process/storage and use the archive for private candidate environments.',
            'Implement coordinated shared edits, rollback and the full M=4 multiple-recipient study.']}
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();path=output/OUTPUT
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():need(path.read_bytes()==raw,'arbor_archive_frozen_contract_changed')
    else:path.write_bytes(raw)
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','arbor_archive_generation_requires_server15')
    raw=generate(a.source_root,a.output_root);print(json.dumps({'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'models_executed':False}))


if __name__=='__main__':main()
