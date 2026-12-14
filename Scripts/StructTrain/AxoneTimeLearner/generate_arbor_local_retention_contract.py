"""Declare real local training with retained recipients; run no models."""
import argparse,hashlib,importlib.util,json,re,socket
from pathlib import Path
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
CHECKS='Tests/Integration/Support/AxoneArborLocalRetentionChecks.inc'
DOC='Docs/StructTrain/AxoneTimeLearner/ArborLocalRetentionProtocol-20261205.ru.md'
LOCAL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P5-local-feedback-observer-v1.json'
OUTPUT='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-arbor-local-retention-v1.json'
FOUNDATIONS=OUTPUT.replace('retention-v1','retention-foundations-v1')
_spec=importlib.util.spec_from_file_location('local_retention_managed_source',Path(__file__).with_name('generate_arbor_managed_sequence_contract.py'))
_prior=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_prior)
CODE=list(dict.fromkeys(_prior.CODE+[CHECKS,DOC,LOCAL,
    *['Libraries/Nmsdk-PulseLib/Core/TimeLearner/'+name+suffix for name in ('AxoneLocalTraining','AxoneLocalTimingRule')for suffix in ('.h','.cpp')],
    'Tests/Integration/Libraries/Test_PulseLib_AxoneLocalTraining.cpp','Tests/Integration/Libraries/Test_PulseLib_AxoneLocalTimingRule.cpp',
    SCRIPTS+'generate_arbor_local_retention_contract.py',SCRIPTS+'Prepare-Server15ArborLocalRetentionSource.py']))


def need(value,reason):
    if not value:raise ValueError('arbor_local_retention_'+reason)


def inventory(source):
    ids=['AxoneArborLocalRetentionCheck.'+name for name in re.findall(r'TEST_F\(AxoneArborLocalRetentionCheck,\s*(\w+)\)',(source/CHECKS).read_text(encoding='utf-8'))]
    need(len(ids)==len(set(ids))==13,'thirteen_real_fixtures')
    need('#include "../Support/AxoneArborLocalRetentionChecks.inc"'in(source/_prior._prior._old.CPP).read_text(encoding='utf-8'),'real_translation_unit')
    return ids


def contracts(source):
    ids=inventory(source);old=_prior.contracts(source)[_prior.FOUNDATIONS]['expected_test_ids']
    local=json.loads((source/LOCAL).read_bytes());need(local['kind']=='axone_local_feedback_observer_contract'and len(local['expected_test_ids'])==61,'retained_local_regression_inventory')
    combined=list(dict.fromkeys(old+local['expected_test_ids']+ids));need(len(combined)==98,'complete_regression_inventory')
    names=list(dict.fromkeys(CODE+[r['workspace_path']for r in local['source_records']]))
    records=[]
    for name in names:
        raw=(source/name).read_bytes().replace(b'\r\n',b'\n')
        records.append(dict(workspace_path=name,canonical_lf_bytes=len(raw),canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    base=dict(schema_version=1,test_target='Test_PulseLib_StorageComponents',runtime_execution_allowed=True,
        source_records=records,maximum_wall_seconds=10800,maximum_memory_bytes=8*1024**3,
        maximum_expected_primary_bytes=2*1024**3,receiver_counts=[1,2,4,8,16],controller_version=3,
        explicit_complete_retained_receiver_inventory=True,retained_receivers_checked_every_sample=True,
        source_pattern_scope='Engineering M=2 at 2000 Hz only. Full five-span M=4 science remains mandatory.',
        physical_feedback_modes=['physical_teacher','receiver_activity'],local_sequential_implemented=False,
        interleaving_implemented=False,shared_plasticity_implemented=False,fresh_joint_evaluation_required=True,
        native_execution_performed=False,scientific_result=None,full_P8_completed=False)
    return {OUTPUT:dict(base,kind='axone_arbor_local_retention_contract',protocol_id='P8-arbor-local-retention-v1',expected_test_ids=ids),
        FOUNDATIONS:dict(base,kind='axone_arbor_local_retention_foundations_contract',protocol_id='P8-arbor-local-retention-foundations-v1',expected_test_ids=combined)}


def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def validate(value,source):
    name={'axone_arbor_local_retention_contract':OUTPUT,'axone_arbor_local_retention_foundations_contract':FOUNDATIONS}.get(value.get('kind'))
    need(name is not None and value==contracts(source)[name],'design_inventory_or_source_changed')
def generate(source,output):
    values=contracts(source)
    for name,value in values.items():
        validate(value,source);raw=encoded(value);need(len(raw)<=1024**2,'file_budget');target=output/name
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():need(target.read_bytes()==raw,'existing_declaration_changed')
        else:target.write_bytes(raw)
    return values
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
    need(socket.gethostname().upper()=='AQUA3060','server15_only');generate(a.source_root,a.output_root)
if __name__=='__main__':main()
