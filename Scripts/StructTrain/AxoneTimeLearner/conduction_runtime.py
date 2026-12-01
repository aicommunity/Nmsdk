"""Bind P1 propagation conditions to genuine metadata and ten-process controls.

No numerical model is executed by this module. Losses of propagated events are
scientific outcomes, distinct from incomplete capture or invalid source inputs.
"""
from __future__ import annotations
from copy import deepcopy
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket
import sys
import xml.etree.ElementTree as ET

from . import conduction_operating_envelope as e
from . import main_evaluation_lineage as h
from . import main_group_admission as control
from .main_capacity import DiskCapacity, record
from .main_execution_budget import guarded_selection, validate_limits
from .windows_group_reservation import private

DIRECTORY=e.BASE+'P1/operating-envelope-runtime-v1/'
PROTOCOL=e.BASE+'protocols/P1-operating-envelope-runtime-v1.json'
PROTOCOL_ID='P1-operating-envelope-runtime-v1'
KIND='axone_conduction_operating_envelope_runtime_condition'
CONTRACT='axone_conduction_operating_envelope_runtime_contract'
PROFILE='conduction-envelope-ten-native-1GiB-v1'
CLAIMS=control.CONTROL/'conduction-envelope-primary-claims-v1'
META=('source_condition_record','binding_source_commit','execution_limits','archive_id','data_root',
      'capacity_policy','dispatch_claim_directory','declaration_admission','group_control_admission',
      'group_resource_profile','binding_version','external_data_inputs','execution_mode')
PLAN_TESTS=('DeclaresAllFamilies','DeclaresThreeColdRepeats','IncludesAllThreeCarriers',
            'CoversThreeClocks','IncludesHalfSecondDelayAndContinuousSequences')
OWN=[e.SCRIPTS+n for n in ('conduction_runtime.py','conduction_primary_claim.py',
    'conduction_group_admission.py','test_conduction_runtime.py','Prepare-Server15ConductionRuntimeSource.py',
    'conduction_operating_envelope.py','test_conduction_operating_envelope.py','Prepare-Server15ConductionEnvelopeSource.py',
    'main_evaluation_lineage.py','main_execution_budget.py','native_group_control_source.py',
    'test_main_group_admission.py','main_training_claim.py','native_group_control_gate.py',
    'native_input_bundle.py')]+control.CONTROL_READERS
OWN += [e.BASE+'protocols/P1-conduction-matrix-dispatch-v1.json']


def limits():
    return dict(maximum_memory_bytes=control.GIB,maximum_wall_seconds=1800,
        maximum_primary_bytes=128*1024**2,maximum_log_bytes=8*1024**2,
        minimum_free_bytes=64*control.GIB,guard_poll_seconds=1.,
        forecast_is_measurement_of_current_condition=False,
        resource_rule='P1-single-window-at-most-70001-samples-explicit-stop-limits-v1')


def source_projection(config):
    value=deepcopy(config)
    for k in META:value.pop(k,None)
    value['kind']='axone_conduction_operating_envelope_condition'
    return value


def condition_valid(recipe,config,selected,memory_bytes,wall_seconds):
    h.need(recipe.get('kind')==CONTRACT and recipe.get('protocol_id')==PROTOCOL_ID and
        recipe.get('runtime_execution_allowed') is True and selected in recipe.get('expected_test_ids',[]),
        'conduction_runtime_recipe')
    guarded_selection(recipe,config,selected);validate_limits(config['execution_limits'])
    h.need(type(config.get('binding_version')) is int and config['binding_version']==1 and
        config.get('group_resource_profile')==PROFILE and config.get('execution_mode')=='owned-group-up-to-ten-native-v1' and
        config['execution_limits']==limits() and memory_bytes==control.GIB and wall_seconds==1800,
        'conduction_runtime_explicit_limits')


def admission(source,commit,data,path,seal):
    """Require all five real C++ metadata tests, without claiming conduction."""
    pointer=h.verified_pointer(data,path,seal,True);folder=h.member(data,pointer['attempt_relative'])
    protocol=h.read(folder/'source-protocol.json');verdict=h.read(folder/'result.json')
    expected={'AxoneConductionEnvelopePlan.'+n for n in PLAN_TESTS}
    h.need(protocol.get('kind')=='axone_conduction_operating_envelope_admission_contract' and
        protocol.get('protocol_id')=='P1-operating-envelope-admission-v1' and
        protocol.get('model_calculate_called_by_tests') is False and
        verdict.get('expected_cases')==5 and verdict.get('selected_test_id') is None and
        set(protocol['expected_test_ids'])==expected,'conduction_runtime_five_actual_metadata_checks_required')
    tests=list(ET.parse(folder/'native-gate/native.xml').iter('testcase'))
    h.need(len(tests)==5 and {t.get('classname')+'.'+t.get('name') for t in tests}==expected and
        all(t.get('status')=='run' and t.get('result')=='completed' and
            not list(t.iter('failure')) and not list(t.iter('skipped')) for t in tests),'conduction_runtime_metadata_xml')
    frozen,declared=h.checked_source({'gate':folder,'protocol':protocol})
    names=[n for n in declared if n.endswith(('.cpp','.h','.inc','CMakeLists.txt'))]
    h.need('Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp' in names,
        'conduction_runtime_metadata_cpp_missing')
    for name in names:h.need(e.source_record(source,name)==declared[name],'conduction_runtime_metadata_cpp_changed:'+name)
    rt=h.read(folder/'runtime.json');trees={}
    for module in ('Libraries/Nmsdk-PulseLib','Rdk'):
        current=control._git(source/module,'rev-parse','HEAD^{tree}')
        old=rt['source_closure'][module]['head']
        h.need(current==control._git(source/module,'rev-parse',old+'^{tree}'),'conduction_runtime_library_changed')
        trees[module]=current
    h.need(control._git(source,'rev-parse','HEAD')==commit,'conduction_runtime_exact_current_source')
    return pointer,trees


def source_condition(source,config):
    ref=config['source_condition_record'];path=h.member(source,ref['workspace_path'])
    h.need(ref['workspace_path']==e.DIRECTORY+'cases/'+config['id']+'.json' and
        e.source_record(source,ref['workspace_path'])==ref,'conduction_runtime_source_record_changed')
    original=h.read(path);e.validate(original,e.sources(source))
    h.need(source_projection(config)==original,'conduction_runtime_scientific_projection_changed')
    return original


def recheck(source,commit,data,config,seal):
    """Revalidate genuine parents and immutable science at the process boundary."""
    source_condition(source,config)
    ptr=config['declaration_admission'];path=h.member(data,ptr['archive_relative'])
    admitted,trees=admission(source,commit,data,path,seal)
    h.need(ptr==pointer_record(data,path,admitted),'conduction_runtime_metadata_binding_changed')
    bound=config['group_control_admission'];control_path=control.checked_record(bound['control_pointer'])
    actual=control._verify_control(data,source,commit,seal,control_path,control_root_commit=bound['control_root_commit'])
    # current_root_commit changes when the 470 generated declarations are committed;
    # the complete compiled/library/reader profile and archived control remain fixed.
    expected=dict(bound,current_root_commit=commit)
    h.need(actual==expected and actual['production_library_trees']==trees,'conduction_runtime_control_binding_changed')
    return actual,trees


def pointer_record(data,path,pointer):
    return dict(archive_relative=Path(path).resolve(strict=True).relative_to(data).as_posix(),
        **record(path),manifest_sha256=pointer['manifest']['sha256'])


def compose(original,source_ref,commit,data,metadata,pool,control_admission):
    """Pure declaration assembly. It is not a replacement for bind/recheck."""
    value=deepcopy(original);value.update(kind=KIND,source_condition_record=deepcopy(source_ref),
        binding_source_commit=commit,execution_limits=limits(),archive_id=h.ARCHIVE,data_root=str(data),
        capacity_policy=deepcopy(pool),dispatch_claim_directory=str(CLAIMS),
        declaration_admission=deepcopy(metadata),group_control_admission=deepcopy(control_admission),
        group_resource_profile=PROFILE,binding_version=1,execution_mode='owned-group-up-to-ten-native-v1')
    return value


def bind(source,commit,data,admission_path,control_root_commit,capacity_directory,output,seal):
    h.need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',commit),
        'conduction_runtime_server15_exact_commit')
    source=private(source);data,marker,_=seal.root_identity(data,h.ARCHIVE)
    h.need(not output.exists(),'conduction_runtime_fresh_output')
    admitted,trees=admission(source,commit,data,admission_path,seal)
    control_path=data/'Seals'/('native-group-control-'+control_root_commit[:8]+'-analysis-01')/'pointer.archive.json'
    ctl=control._verify_control(data,source,commit,seal,control_path,control_root_commit=control_root_commit)
    h.need(ctl['production_library_trees']==trees,'conduction_runtime_parent_profile_disagrees')
    pool=DiskCapacity(capacity_directory);cap=pool.capability
    h.need(private(cap['disk_root'])==data and cap['storage_id']==h.ARCHIVE and cap['volume_serial']==marker['volume_serial'],
        'conduction_runtime_capacity_volume')
    policy=dict(registry_directory=str(pool.directory),capability_record=record(pool.directory/'capability.json'))
    manifest=h.read(source/(e.DIRECTORY+'manifest.json'));rows=manifest['condition_records']
    h.need(len(rows)==468 and len({r['workspace_path'] for r in rows})==468,'conduction_runtime_complete_source_inventory')
    originals={r['id']:r for r in e.cases(source)};files={};configs={}
    def put(name,value):
        raw=e.encoded(value);h.need(len(raw)<=1024**2 and name not in files,'conduction_runtime_file_limit')
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);files[name]=raw
    metadata=pointer_record(data,admission_path,admitted)
    for ref in rows:
        name=ref['workspace_path'];h.need(e.source_record(source,name)==ref,'conduction_runtime_source_inventory_changed')
        original=h.read(source/name);h.need(original==originals.pop(original['id']),'conduction_runtime_source_declaration_disagrees')
        value=compose(original,ref,commit,data,metadata,policy,ctl)
        paths=[('archive_marker',data/'archive.root.json'),('declaration_admission',admission_path),
               ('ten_worker_control',control_path),('capacity_policy',pool.directory/'capability.json')]
        value['external_data_inputs']=[dict(name=k,path=str(p),**record(p)) for k,p in paths]
        source_condition(source,value);path=DIRECTORY+'cases/'+value['id']+'.json';put(path,value)
        configs[value['id']]=e.source_record(output,path)
    h.need(not originals,'conduction_runtime_missing_source_conditions')
    put(DIRECTORY+'conditions.json',dict(kind='axone_conduction_operating_envelope_runtime_index',schema_version=1,
        protocol_id=PROTOCOL_ID,configurations=configs,models_executed=False,conditions=468,
        native_group_sizes=[10]*46+[8],reader_parallelism=1,repeat_semantics='three_initializations_not_random_replicates'))
    names=set(OWN)|set(e.OWN)|{e.source_name(s) for s in e.SPANS}|{e.DIRECTORY+'manifest.json'}|{r['workspace_path'] for r in rows}
    names|=set(files)
    records=[e.source_record(output if n in files else source,n) for n in sorted(names)]
    put(PROTOCOL,dict(kind=CONTRACT,schema_version=1,protocol_id=PROTOCOL_ID,runtime_execution_allowed=True,
        test_target='Test_PulseLib_StorageComponents',source_records=records,expected_test_ids=[e.PREFIX+n for n in sorted(configs)],
        bound_condition_ids=sorted(configs),one_guarded_condition_per_process_required=True,full_matrix_execution_allowed=False,
        owned_native_group_required=True,maximum_native_workers=10,models_executed_by_binder=False,
        learning_allowed=False,classification_evaluated=False,scientific_result=None))
    return files


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source-root','data-root','admission-pointer','capacity-directory','output-root'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);p.add_argument('--control-root-commit',required=True);a=p.parse_args()
    seal=h.load('conduction_binding_archive',a.source_root/(e.SCRIPTS+'Seal-Server15Attempt.py'))
    files=bind(a.source_root,a.root_commit,a.data_root,a.admission_pointer,a.control_root_commit,a.capacity_directory,a.output_root,seal)
    print(json.dumps(dict(generated_files=len(files),models_executed=False)))

if __name__=='__main__':main()
