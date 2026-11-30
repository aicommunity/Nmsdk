"""Freeze delay-transaction engineering fixtures and their integrated regressions."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket

_spec=importlib.util.spec_from_file_location('arbor_readout_inventory',Path(__file__).with_name('generate_arbor_readout_contract.py'))
_old=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_old)
OUTPUT=_old.BASE+'P8-shared-delay-transaction-v1.json'
FOUNDATIONS_OUTPUT=_old.BASE+'P8-arbor-foundations-v2.json'
CODE=_old.CODE+['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneSharedDelayTransaction.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneSharedDelayTransaction.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeCalibrationCriterion.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeRecognitionTrial.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeRecognitionTrial.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeRecognitionObservationValidation.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeThresholdSupport.h',
    'Scripts/StructTrain/AxoneTimeLearner/generate_arbor_readout_contract.py']


def need(value,reason):
    if not value:raise ValueError(reason)


def generate(source,output):
    old=[name for group in _old.inventory(source).values() for name in group]
    names=re.findall(r'TEST_F\(AxoneSharedDelayTransactionCheck,\s*(\w+)\)',(source/_old.CPP).read_text(encoding='utf-8'))
    need(len(names)==len(set(names))==14 and len(old)==77,'shared_transaction_actual_cpp_inventory')
    ids=['AxoneSharedDelayTransactionCheck.'+name for name in names];records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    results=[]
    for path,kind,protocol,selected in [(OUTPUT,'axone_shared_delay_transaction_contract','P8-shared-delay-transaction-v1',ids),
            (FOUNDATIONS_OUTPUT,'axone_arbor_transaction_foundations_contract','P8-arbor-foundations-v2',old+ids)]:
        value={'kind':kind,'schema_version':1,'protocol_id':protocol,'test_target':'Test_PulseLib_StorageComponents',
            'runtime_execution_allowed':True,'expected_test_ids':selected,'source_records':records,
            'maximum_wall_seconds':3600,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':1073741824,
            'native_execution_performed':False,'scientific_result':None,'full_P8_completed':False,
            'source_pattern_scope':'Engineering M=2 target and M=3 foil; these do not replace the five common M=4 corpora.',
            'scope':'Actual exclusive delay transaction, all-recipient native-spike calibration matrices in a private environment, no loss of a previously correct trial, physical live-write rollback and unchanged working clock.',
            'not_attested':['Training convergence or calibrated recipient quality.','Independent Test.','Post-commit live replay.',
                'Shared structural attachment/rollback.','Dynamic checkpoint restoration.','Biophysical myelination learning.'],
            'remaining_before_scientific_use':['Compile and execute every full native case with closed process and archive evidence.',
                'Independently read physical and native-history traces and every negative outcome.',
                'Repeat the accepted nine-window M=4 regression on this SDK.',
                'Verify recipient conflicts with real learned models, post-commit live replay, actual attachment and five-span P8 experiments.']}
        raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();target=output/path;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():need(target.read_bytes()==raw,'shared_transaction_frozen_contract_changed')
        else:target.write_bytes(raw)
        results.append(raw)
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','shared_transaction_generation_requires_server15')
    print(json.dumps({'contracts':len(generate(a.source_root,a.output_root)),'models_executed':False}))


if __name__=='__main__':main()
