"""Declare real complete local sessions on an existing arbor; no models."""
import argparse,hashlib,importlib.util,json,re,socket
from pathlib import Path
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
CHECKS='Tests/Integration/Support/AxoneArborLocalSequenceChecks.inc'
DOC='Docs/StructTrain/AxoneTimeLearner/ArborLocalSequenceProtocol-20261205.ru.md'
OUTPUT='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-local-sequence-v1.json'
FOUNDATIONS=OUTPUT.replace('sequence-v1','sequence-foundations-v1')
_spec=importlib.util.spec_from_file_location('local_sequence_retention_source',Path(__file__).with_name('generate_arbor_local_retention_contract.py'))
_prior=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_prior)
LOCAL=_prior.LOCAL
CODE=list(dict.fromkeys(_prior.CODE+[CHECKS,DOC,
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborLocalSequence.h',
    'Libraries/Nmsdk-PulseLib/Core/TimeLearner/AxoneArborLocalSequence.cpp',
    SCRIPTS+'generate_arbor_local_sequence_contract.py',SCRIPTS+'Prepare-Server15ArborLocalSequenceSource.py']))
CODE.append('Docs/StructTrain/AxoneTimeLearner/DistinctArborFixtureArtifacts-20261205.ru.md')
def need(value,reason):
    if not value:raise ValueError('arbor_local_sequence_'+reason)
def contracts(source):
    ids=['AxoneArborLocalSequenceCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborLocalSequenceCheck,\s*(\w+)\)',(source/CHECKS).read_text(encoding='utf-8'))]
    need(len(ids)==len(set(ids))==17,'seventeen_real_fixtures')
    cpp=(source/'Tests/Integration/Libraries/Test_PulseLib_AxoneNativeProbe.cpp').read_text(encoding='utf-8')
    need('#include "../Support/AxoneArborLocalSequenceChecks.inc"'in cpp and '#include "TimeLearner/AxoneArborLocalSequence.h"'in cpp,'real_translation_unit')
    old=_prior.contracts(source)[_prior.FOUNDATIONS];combined=list(dict.fromkeys(old['expected_test_ids']+ids));need(len(combined)==115,'complete_regression_inventory')
    records=[]
    for name in dict.fromkeys(CODE+[r['workspace_path']for r in old['source_records']]):
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n');records.append(dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    base=dict(schema_version=1,test_target='Test_PulseLib_StorageComponents',runtime_execution_allowed=True,
        source_records=records,maximum_wall_seconds=10800,maximum_memory_bytes=8*1024**3,maximum_expected_primary_bytes=2*1024**3,
        receiver_counts=[1,2,4,8,16],controller_version=3,complete_local_sessions=True,local_sequential_implemented=True,
        temporary_physical_feedback_owned=True,original_physics_and_clock_retained=True,
        source_pattern_scope='Engineering M=2 at 2000 Hz only. Full five-span M=4 science remains mandatory.',
        interleaving_implemented=False,shared_plasticity_implemented=False,fresh_joint_evaluation_required=True,
        fixture_artifact_policy='distinct_attachment_ordinal_and_controller_report_ordinal_v1',
        native_execution_performed=False,scientific_result=None,full_P8_completed=False)
    return {OUTPUT:dict(base,kind='axone_arbor_local_sequence_contract',protocol_id='P8-arbor-local-sequence-v1',expected_test_ids=ids),
        FOUNDATIONS:dict(base,kind='axone_arbor_local_sequence_foundations_contract',protocol_id='P8-arbor-local-sequence-foundations-v1',expected_test_ids=combined)}
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def validate(value,source):
    name={'axone_arbor_local_sequence_contract':OUTPUT,'axone_arbor_local_sequence_foundations_contract':FOUNDATIONS}.get(value.get('kind'))
    need(name is not None and value==contracts(source)[name],'design_inventory_or_source_changed')
def generate(source,output):
    values=contracts(source)
    for name,value in values.items():
        validate(value,source);raw=encoded(value);need(len(raw)<=1024**2,'file_budget');target=output/name;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():need(target.read_bytes()==raw,'existing_declaration_changed')
        else:target.write_bytes(raw)
    return values
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
    need(socket.gethostname().upper()=='AQUA3060','server15_only');generate(a.source_root,a.output_root)
if __name__=='__main__':main()
