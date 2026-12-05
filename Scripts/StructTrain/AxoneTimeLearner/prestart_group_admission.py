"""Original live P4 admission plus an immutable, proven no-start predecessor."""
from __future__ import annotations
from pathlib import Path
import hashlib

from Scripts.StructTrain.AxoneTimeLearner import main_group_admission as original
from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
from Scripts.StructTrain.AxoneTimeLearner.main_evaluation_lineage import load as module
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load,need,private,record,write
import prestart_training_recovery as recovery


def binding_valid(path,spec,seal,*,expected_condition=None,expected_phase=None):
    binding=load(path)
    need(set(binding)=={'kind','schema_version','condition','primary_claim','capacity_ticket','ten_control_pointer',
        'canonical_phase_pointer','prestart_recovery'} and binding['kind']=='axone_main_group_slot_binding' and
        type(binding['schema_version']) is int and binding['schema_version']==1,'prestart_group_binding_schema')
    source=private(spec['source_root']).resolve(strict=True);data=private(spec['data_root']).resolve(strict=True)
    config_path=original.checked_record(binding['condition'])
    need(config_path.is_relative_to(source) and (expected_condition is None or config_path==Path(expected_condition).resolve(strict=True)),
        'prestart_group_condition_path')
    config=load(config_path);recipe=load(spec['protocol'])
    original.condition_valid(recipe,config,spec['test_id'],spec['memory_bytes'],spec['wall_seconds'])
    condition_path=private(source/config['source_condition_record']['workspace_path']).resolve(strict=True)
    need(condition_path.is_relative_to(source),'prestart_group_condition_escape')
    raw=condition_path.read_bytes().replace(b'\r\n',b'\n');ref=config['source_condition_record']
    need(len(raw)==ref['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==ref['canonical_lf_sha256'],
        'prestart_group_scientific_condition_changed')
    condition=load(condition_path);proof=binding['prestart_recovery']
    need(condition['id']==config['id'] and condition['method']=='axone' and set(proof)=={'plan','bin_commit','successor_claim'},
        'prestart_group_condition_identity')
    plan=original.checked_record(proof['plan'])
    admitted=recovery.verify(plan,proof['bin_commit'],data=data,source=source,config=config,condition=condition,seal=seal)
    need(Path(spec['output']).name==admitted['successor_attempt_id'] and spec['source_root_commit']==recovery.ROOT,
        'prestart_group_successor_identity')
    claim=original.checked_record(binding['primary_claim'])
    need(record(claim)==admitted['original_primary_claim'],'prestart_group_original_claim_changed')
    successor=original.checked_record(proof['successor_claim'])
    key=hashlib.sha256(admitted['original_primary_claim']['sha256'].encode()).hexdigest()
    need(successor==recovery.CTL/'main-training-prestart-recovery-claims-v1'/key/'claim.json' and load(successor)==admitted,
        'prestart_group_successor_guard_changed')
    ticket=original.checked_record(binding['capacity_ticket'])
    need(ticket.is_relative_to(data/'Reservations/MainDisk'),'prestart_group_ticket_scope')
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    allocation=pool.admit(ticket,case_id=config['id'],root_commit=recovery.ROOT,storage_id=original.ARCHIVE,
        minimum_bytes=config['execution_limits']['maximum_primary_bytes']+original.GIB)
    need(allocation['ticket']['attempt_id']==admitted['successor_attempt_id'],'prestart_group_successor_capacity')
    phase=binding['canonical_phase_pointer']
    need(phase is not None and condition['initial_state']['seed_index'] is not None,'prestart_group_heterogeneous_phase')
    phase=original.checked_record(phase)
    need(expected_phase is None or phase==Path(expected_phase).resolve(strict=True),'prestart_group_phase_pointer')
    from Scripts.StructTrain.AxoneTimeLearner.main_canonical_phase import require_phase
    require_phase(source,recovery.ROOT,data,config['id'],phase,seal)
    control=original.checked_record(binding['ten_control_pointer'])
    need(binding['ten_control_pointer']==config['group_control_admission']['control_pointer'],'prestart_group_control_changed')
    return original.verify_control(data,source,recovery.ROOT,seal,control),admitted


def prepare_tickets(reservation,manifest,specifications,bindings,seal):
    need(len(manifest['workers'])==10 and set(bindings)==set(specifications)==set(recovery.IDS),'prestart_group_ten_fixed_conditions')
    common.specifications_valid(specifications,manifest,_recipe_validator=original.recipe_valid)
    directory=reservation.directory/'groups'/manifest['group_id'];extra={}
    for i,worker in enumerate(manifest['workers']):
        selected=worker['case_id'];path=directory/('scientific-binding-'+str(i)+'.json')
        write(path,bindings[selected]);binding_valid(path,specifications[selected],seal)
        extra[selected]={'scientific_binding':record(path)}
    return common._prepare_tickets(reservation,manifest,specifications,scope=original.SCOPE,schema_version=2,
        recipe_validator=original.recipe_valid,extra=extra)


def admit(path,*,main_condition,canonical_phase,prestart_plan,prestart_bin_commit,**args):
    source=Path(args['source_root']).resolve(strict=True)
    seal=module('prestart_group_native_archive',source/original.SCRIPTS/'Seal-Server15Attempt.py');captured={}
    def check(ticket,recipe):
        binding_path=original.checked_record(ticket['scientific_binding'])
        directory=Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        need(binding_path.parent==directory and len(load(directory/'manifest.json')['workers'])==10,'prestart_group_binding_directory')
        bound=load(binding_path)['prestart_recovery']
        need(original.checked_record(bound['plan'])==Path(prestart_plan).resolve(strict=True) and
            bound['bin_commit']==prestart_bin_commit,'prestart_group_cli_binding_disagrees')
        spec=dict(source_root=args['source_root'],source_root_commit=args['source_root_commit'],data_root=args['data_root'],
            protocol=args['protocol'],test_id=args['selected_test_id'],output=args['output'],
            memory_bytes=args['memory_bytes'],wall_seconds=args['wall_seconds'])
        captured['control'],captured['recovery']=binding_valid(binding_path,spec,seal,
            expected_condition=main_condition,expected_phase=canonical_phase)
        captured['path']=binding_path
    value=common._admit(path,**args,scope=original.SCOPE,schema_version=2,binding_validator=check)
    value.update(scientific_condition_admitted=True,scientific_execution_authorized=True,training_attested=False,
        control_admission=captured['control'],prestart_recovery=captured['recovery'])
    value['external_data_inputs']+=[{'name':'main_group_scientific_binding',**record(captured['path'])}]
    return value
