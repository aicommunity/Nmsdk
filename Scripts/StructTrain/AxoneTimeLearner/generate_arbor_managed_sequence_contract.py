"""Declare real sequential managed sessions; execute no C++ or models."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket

SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
CHECKS='Tests/Integration/Support/AxoneArborManagedSequenceChecks.inc'
DOC='Docs/StructTrain/AxoneTimeLearner/ArborManagedSequenceProtocol-20261205.ru.md'
OUTPUT='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-managed-sequence-v1.json'
FOUNDATIONS=OUTPUT.replace('sequence-v1','sequence-foundations-v1')
_spec=importlib.util.spec_from_file_location('managed_sequence_prior_binding',Path(__file__).with_name('generate_arbor_training_binding_contract.py'))
_prior=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_prior)
CODE=list(dict.fromkeys(_prior.CODE+[
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborManagedSequence.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborManagedSequence.cpp',
    *['Libraries/Nmsdk-PulseLib/Core/TimeLearner/'+name+suffix for name in
        ('AxoneManagedTraining','AxoneNativeProbe','AxoneReceiverEdit')for suffix in ('.h','.cpp')],
    *['Libraries/Nmsdk-PulseLib/Core/'+name+suffix for name in
        ('NDatasetMatrix','NPulseGenerator')for suffix in ('.h','.cpp')],
    'Rdk/Core/Engine/UContainer.h','Rdk/Core/Engine/UContainer.cpp',CHECKS,DOC,
    SCRIPTS+'generate_arbor_managed_sequence_contract.py',SCRIPTS+'Prepare-Server15ArborManagedSequenceSource.py']))


def need(value,reason):
    if not value:raise ValueError('arbor_managed_sequence_'+reason)


def inventory(source):
    ids=['AxoneArborManagedSequenceCheck.'+name for name in re.findall(
        r'TEST_F\(AxoneArborManagedSequenceCheck,\s*(\w+)\)',(source/CHECKS).read_text(encoding='utf-8'))]
    need(len(ids)==len(set(ids))==10,'ten_real_fixture_ids')
    cpp=(source/_prior._old.CPP).read_text(encoding='utf-8')
    need('#include "../Support/AxoneArborManagedSequenceChecks.inc"'in cpp and
        '#include "TimeLearner/AxoneArborManagedSequence.h"'in cpp,'translation_unit_includes')
    return ids


def contracts(source):
    ids=inventory(source);old=_prior.inventory(source);records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append(dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    base=dict(schema_version=1,test_target='Test_PulseLib_StorageComponents',runtime_execution_allowed=True,
        source_records=records,maximum_wall_seconds=7200,maximum_memory_bytes=8*1024**3,
        maximum_expected_primary_bytes=2*1024**3,receiver_counts=[1,2,4,8,16],
        source_pattern_scope='Engineering M=2 at 2000 Hz only; five-span M=4 remains mandatory.',
        controller_version=2,complete_managed_sessions=True,interleaving_implemented=False,
        local_sequential_implemented=False,shared_plasticity_implemented=False,
        fresh_joint_evaluation_required=True,native_execution_performed=False,scientific_result=None,full_P8_completed=False)
    return {OUTPUT:dict(base,kind='axone_arbor_managed_sequence_contract',protocol_id='P8-arbor-managed-sequence-v1',expected_test_ids=ids),
        FOUNDATIONS:dict(base,kind='axone_arbor_managed_sequence_foundations_contract',
            protocol_id='P8-arbor-managed-sequence-foundations-v1',expected_test_ids=old+ids)}


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def validate(value,source):
    kinds={'axone_arbor_managed_sequence_contract':OUTPUT,'axone_arbor_managed_sequence_foundations_contract':FOUNDATIONS}
    name=kinds.get(value.get('kind'))
    need(name is not None and value==contracts(source)[name],'design_inventory_or_source_changed')


def generate(source,output):
    values=contracts(source)
    for name,value in values.items():
        validate(value,source)
        raw=encoded(value);need(len(raw)<=1024**2,'file_budget');target=output/name
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():need(target.read_bytes()==raw,'existing_declaration_changed')
        else:target.write_bytes(raw)
    return values


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
    need(socket.gethostname().upper()=='AQUA3060','server15_only');values=generate(a.source_root,a.output_root)
    print(json.dumps(dict(declarations=len(values),managed_cases=10,foundation_cases=24,models_executed=False)))


if __name__=='__main__':main()
