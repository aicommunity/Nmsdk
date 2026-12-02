"""Declare prepared physical branch attachment and its complete P8 regressions."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket

_spec=importlib.util.spec_from_file_location('shared_transaction_inventory',Path(__file__).with_name('generate_shared_delay_transaction_contract.py'))
_previous=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_previous)
OUTPUT=_previous._old.BASE+'P8-prepared-arbor-attachment-v5.json'
FOUNDATIONS_OUTPUT=_previous._old.BASE+'P8-arbor-foundations-v7.json'
CODE=_previous.CODE+['Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborAttachment.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborAttachment.cpp',
    'Tests/Integration/Libraries/Test_PulseLib_AxoneCanonicalStudy.cpp',
    'Libraries/Nmsdk-PulseLib/Core/NPulseGenerator.cpp','Libraries/Nmsdk-PulseLib/Core/NDatasetMatrix.cpp',
    'Rdk/Core/Engine/UContainer.h','Rdk/Core/Engine/UContainer.cpp','Rdk/Core/Engine/UNet.h','Rdk/Core/Engine/UNet.cpp',
    'Rdk/Core/Engine/UComponent.h','Rdk/Core/Engine/UComponent.cpp',
    'Rdk/Core/Engine/UItem.h','Rdk/Core/Engine/UItem.cpp','Rdk/Core/Engine/UEPtr.h',
    'Scripts/StructTrain/AxoneTimeLearner/generate_shared_delay_transaction_contract.py']
CODE += ['Tests/Integration/Support/AxoneJsonIdentitySnapshot.h',
    'Tests/Integration/Support/AxoneEvaluationLineage.h',
    'Tests/Integration/Support/AxoneStudyArtifacts.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArchiveLineage.h']


def need(value,reason):
    if not value:raise ValueError(reason)


def generate(source,output):
    cpp=(source/_previous._old.CPP).read_text(encoding='utf-8')
    previous=[name for group in _previous._old.inventory(source).values() for name in group]
    transactions=re.findall(r'TEST_F\(AxoneSharedDelayTransactionCheck,\s*(\w+)\)',cpp)
    names=re.findall(r'TEST_F\(AxoneArborAttachmentCheck,\s*(\w+)\)',cpp)
    need(len(transactions)==len(set(transactions))==14 and len(previous)==77 and len(names)==len(set(names))==15,'attachment_actual_cpp_inventory')
    previous+=['AxoneSharedDelayTransactionCheck.'+name for name in transactions]
    ids=['AxoneArborAttachmentCheck.'+name for name in names];records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':name,'canonical_lf_bytes':len(raw),'canonical_lf_sha256':hashlib.sha256(raw).hexdigest()})
    results=[]
    for name,kind,protocol,selected in [(OUTPUT,'axone_arbor_attachment_contract','P8-prepared-arbor-attachment-v5',ids),
            (FOUNDATIONS_OUTPUT,'axone_arbor_attachment_foundations_contract','P8-arbor-foundations-v7',previous+ids)]:
        value={'kind':kind,'schema_version':1,'protocol_id':protocol,'test_target':'Test_PulseLib_StorageComponents',
            'runtime_execution_allowed':True,'expected_test_ids':selected,'source_records':records,
            'maximum_wall_seconds':3600,'maximum_memory_bytes':4294967296,'maximum_expected_primary_bytes':2147483648,
            'native_execution_performed':False,'scientific_result':None,'full_P8_completed':False,
            'scope':'Clone the complete prepared carrier physics, attach at a real existing SegmentN, add one receiver, preserve old identities and traces, and roll back partial/complete structural installation failures.',
            'source_pattern_scope':'Engineering M=2. The five common M=4 corpora remain mandatory for the scientific P8 study.',
            'direct_trace_files':{'attachment':['before_attachment.csv','after_attachment_direct.csv'],
                'rollback':['before_rollback.csv','after_rollback.csv'],
                'unchanged_readout_controls':'direct.csv','existing_files_must_not_be_overwritten':True},
            'endpoint_transform':'The prepared primary tree Output is explicitly mapped to its copied terminal section, with the old working primary Output unchanged. No calibration certificate is transferred.',
            'not_attested':['Recognition after upstream attachment.','Training or calibration certificate reuse.','Dynamic checkpoint restoration.','Scientific multiple-recipient interference results.'],
            'remaining_before_scientific_use':['Compile and run the complete native inventory with captured process and archive evidence.',
                'Independently compare every old trace and read all new terminal events, prepared profiles, physical archives and negative outcomes.',
                'Repeat the accepted nine-window M=4 regression on this SDK.',
                'Run fresh joint recognition/calibration checks after attachment with real learned recipients and all five common input spans.']}
        raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode();target=output/name;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():need(target.read_bytes()==raw,'attachment_frozen_contract_changed')
        else:target.write_bytes(raw)
        results.append(raw)
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','attachment_generation_requires_server15')
    print(json.dumps({'contracts':len(generate(a.source_root,a.output_root)),'models_executed':False}))


if __name__=='__main__':main()
