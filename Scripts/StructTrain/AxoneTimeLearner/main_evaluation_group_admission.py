"""Bind one genuine main P6 parent and permanent claim to a live ten-worker slot."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from . import native_group_admission as common
from . import main_group_admission as control
from . import main_evaluation_claim as claims
from .main_execution_budget import guarded_selection,validate_limits
from .windows_group_reservation import load,need,private,record,write

SCOPE='main_evaluation_ten_workers_v1'
PROFILE='main-evaluation-ten-native-1GiB-v1'
PROTOCOL='P6-main-axone-evaluation-v3'
PREFIX='P6Main/AxoneMainEvaluation.ImportsCalibratesAndEvaluatesDeclaredOutcome/'
GIB=1024**3


def recipe_valid(recipe,selected):
    need(type(selected) is str and recipe.get('kind')=='axone_main_evaluation_contract' and
        recipe.get('protocol_id')==PROTOCOL and recipe.get('runtime_execution_allowed') is True and
        recipe.get('group_execution_allowed') is True and type(recipe.get('maximum_native_workers')) is int and
        recipe['maximum_native_workers']==10 and recipe.get('group_resource_profile')==PROFILE and
        selected in recipe.get('expected_test_ids',[]) and selected.startswith(PREFIX),
        'main_eval_group_recipe')


def condition_valid(recipe,config,selected,memory_bytes,wall_seconds):
    recipe_valid(recipe,selected);guarded_selection(recipe,config,selected);validate_limits(config['execution_limits'])
    need(config.get('group_resource_profile')==PROFILE and type(config.get('binding_version')) is int and
        config['binding_version']==4 and config['execution_limits']['maximum_memory_bytes']==memory_bytes==GIB and
        config['execution_limits']['maximum_wall_seconds']==wall_seconds,
        'main_eval_group_explicit_resource_configuration_required')


def apply_resource_profile(config,control_admission):
    """Change execution metadata only. Actual control verification is separate."""
    value=deepcopy(config);validate_limits(value['execution_limits'])
    need('group_resource_profile' not in value and 'group_control_admission' not in value,
        'main_eval_group_profile_already_applied')
    value['execution_limits']['maximum_memory_bytes']=GIB
    value['execution_limits']['resource_rule']+='-main-evaluation-ten-worker-memory-v1'
    value.update(binding_version=4,group_resource_profile=PROFILE,group_control_admission=deepcopy(control_admission))
    return value


def binding_valid(binding_path,spec,seal,*,expected_condition=None):
    from . import run_main_evaluation_pipeline as pipeline
    from . import main_evaluation_first_execution as first_execution
    binding_path=private(binding_path).resolve(strict=True);binding=load(binding_path)
    need(set(binding)=={'kind','schema_version','condition','primary_claim','capacity_ticket','ten_control_pointer','training_identity'} and
        binding['kind']=='axone_main_evaluation_group_slot_binding' and type(binding['schema_version']) is int and
        binding['schema_version']==1,'main_eval_group_binding_schema')
    source=private(spec['source_root']).resolve(strict=True);data=private(spec['data_root']).resolve(strict=True)
    condition_path=control.checked_record(binding['condition']);config=load(condition_path)
    need(condition_path.is_relative_to(source) and (expected_condition is None or
        condition_path==Path(expected_condition).resolve(strict=True)),'main_eval_group_condition_path_disagrees')
    condition_valid(load(spec['protocol']),config,spec['test_id'],spec['memory_bytes'],spec['wall_seconds'])
    c=pipeline.context(SimpleNamespace(source_root=source,root_commit=spec['source_root_commit'],
        data_root=data,condition_id=config['id']))
    need(c.config==config and c.attempt==Path(spec['output']).name,'main_eval_group_pipeline_attempt_or_configuration')
    _,identity=claims.primary_identity(config['id'],config['training_binding'])
    need(binding['training_identity']==identity,'main_eval_group_original_training_identity')
    claim=control.checked_record(binding['primary_claim'])
    need(claim==first_execution.existing(c,spec['source_root_commit']),
        'main_eval_group_primary_claim_disagrees')
    ticket=control.checked_record(binding['capacity_ticket'])
    need(ticket.is_relative_to(data/'Reservations/MainDisk') and load(ticket)['attempt_id']==c.attempt,
        'main_eval_group_capacity_attempt_or_scope')
    c.pool.admit(ticket,case_id=config['id'],root_commit=spec['source_root_commit'],storage_id=control.ARCHIVE,
        minimum_bytes=config['execution_limits']['maximum_primary_bytes']+GIB)
    ten=control.checked_record(binding['ten_control_pointer'])
    need(binding['ten_control_pointer']==config['group_control_admission']['control_pointer'],
        'main_eval_group_bound_control_pointer_disagrees')
    admitted=control._verify_control(data,source,spec['source_root_commit'],seal,ten,
        control_root_commit=config['group_control_admission']['control_root_commit'])
    return admitted,binding


def prepare_tickets(reservation,manifest,specifications,bindings,seal):
    need(len(manifest['workers'])==10 and set(bindings)==set(specifications),'main_eval_group_exact_ten_conditions')
    common.specifications_valid(specifications,manifest,_recipe_validator=recipe_valid)
    directory=reservation.directory/'groups'/manifest['group_id'];extra={}
    for i,worker in enumerate(manifest['workers']):
        case=worker['case_id'];path=directory/('scientific-binding-'+str(i)+'.json')
        write(path,bindings[case]);binding_valid(path,specifications[case],seal)
        extra[case]={'scientific_binding':record(path)}
    return common._prepare_tickets(reservation,manifest,specifications,scope=SCOPE,schema_version=2,
        recipe_validator=recipe_valid,extra=extra)


def admit(path,*,main_condition,**args):
    from .main_evaluation_lineage import load as module
    source=Path(args['source_root']).resolve(strict=True)
    seal=module('main_eval_group_admission_archive',source/control.SCRIPTS/'Seal-Server15Attempt.py')
    captured={}
    def check(ticket,recipe):
        spec=dict(source_root=args['source_root'],source_root_commit=args['source_root_commit'],
            data_root=args['data_root'],protocol=args['protocol'],test_id=args['selected_test_id'],
            output=args['output'],memory_bytes=args['memory_bytes'],wall_seconds=args['wall_seconds'])
        binding_path=control.checked_record(ticket['scientific_binding'])
        directory=Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        need(binding_path.parent==directory and len(load(directory/'manifest.json')['workers'])==10,
            'main_eval_group_binding_outside_ten_worker_group')
        captured['control'],captured['binding']=binding_valid(binding_path,spec,seal,expected_condition=main_condition)
        captured['path']=binding_path
    value=common._admit(path,**args,scope=SCOPE,schema_version=2,binding_validator=check)
    value.update(scientific_condition_admitted=True,scientific_execution_authorized=True,
        training_attested=False,classification_attested=False,control_admission=captured['control'])
    value['external_data_inputs']+=[{'name':'main_evaluation_group_scientific_binding',**record(captured['path'])}]
    return value
