"""Freeze actual existing-arbor controller fixtures; execute no model."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import socket

SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
DOC='Docs/StructTrain/AxoneTimeLearner/ArborTrainingBindingProtocol-20261203.ru.md'
CHECKS='Tests/Integration/Support/AxoneArborTrainingBindingChecks.inc'
OUTPUT='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-training-binding-v1.json'
_spec=importlib.util.spec_from_file_location('arbor_training_prior_inventory',Path(__file__).with_name('generate_arbor_readout_contract.py'))
_old=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_old)
CODE=list(dict.fromkeys(_old.CODE+[
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborTrainingBinding.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborAttachment.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborAttachment.cpp',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeOperationChecks.h',
    'Tests/Integration/Libraries/CMakeLists.txt',CHECKS,DOC,
    SCRIPTS+'generate_arbor_readout_contract.py',SCRIPTS+'generate_arbor_training_binding_contract.py']))


def need(value,reason):
    if not value:raise ValueError('arbor_training_contract_'+reason)


def inventory(source):
    text=(source/CHECKS).read_text(encoding='utf-8')
    ids=['AxoneArborTrainingBindingCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborTrainingBindingCheck,\s*(\w+)\)',text)]
    need(len(ids)==len(set(ids))==14,'fourteen_actual_fixture_ids')
    cpp=(source/_old.CPP).read_text(encoding='utf-8')
    need('#include "../Support/AxoneArborTrainingBindingChecks.inc"' in cpp and
        '#include "TimeLearner/AxoneArborTrainingBinding.h"' in cpp,'actual_test_translation_unit_includes')
    _old.inventory(source)
    return ids


def contract(source):
    ids=inventory(source);records=[]
    for name in CODE:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append(dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    return dict(kind='axone_arbor_training_binding_contract',schema_version=1,protocol_id='P8-arbor-training-binding-v1',
        test_target='Test_PulseLib_StorageComponents',runtime_execution_allowed=True,expected_test_ids=ids,source_records=records,
        maximum_wall_seconds=7200,maximum_memory_bytes=8*1024**3,maximum_expected_primary_bytes=2*1024**3,
        native_execution_performed=False,scientific_result=None,full_P8_completed=False,
        source_pattern_scope='Engineering M=2 only; five-span M=4 training remains mandatory and separate.',
        receiver_counts=[1,2,4,8,16],training_performed_by_attachment=False,independent_test_attested=False,
        scope='Add one network-owned existing learner to a selected recipient with actual exclusive terminal dependencies; retain every physical root, link, lifecycle, clock and source; remove controller before passive readout.',
        remaining_before_scientific_use=[
            'Build the full SDK and execute all fourteen Native fixtures; source checks do not prove C++ correctness.',
            'Verify all original and post-detach traces, negative admissions, actual leases and process closure.',
            'Recheck the current P8 foundations and the original M4 control on the same accepted runtime.',
            'Execute sequential and alternating multi-recipient training on the five unchanged M4 corpora.',
            'Separate new models, fresh verification, Cal, frozen Test and retention of every previous recipient.',
            'Shared-delay proposals, coordinated commit/rollback and training of shared paths remain separate work.'])


def validate(value,source):
    need(value==contract(source),'frozen_design_inventory_or_source_changed')


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def generate(source,output):
    value=contract(source);validate(value,source);raw=encoded(value);path=output/OUTPUT
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():need(path.read_bytes()==raw,'existing_contract_bytes_changed')
    else:path.write_bytes(raw)
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','server15_only')
    raw=generate(a.source_root,a.output_root);print(json.dumps(dict(bytes=len(raw),native_fixtures_declared=14,models_executed=False)))


if __name__=='__main__':main()
