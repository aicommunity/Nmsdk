"""Admit P1 science in owned groups of ten, or the declared final eight."""
from pathlib import Path
from . import native_group_admission as common
from . import main_group_admission as control
from . import conduction_runtime as r
from . import conduction_primary_claim as claims
from .main_capacity import DiskCapacity
from .windows_group_reservation import load,need,private,record,write

SCOPE='conduction_envelope_ten_workers_v1'

def recipe_valid(recipe,selected):
    need(recipe.get('kind')==r.CONTRACT and recipe.get('protocol_id')==r.PROTOCOL_ID and
        recipe.get('runtime_execution_allowed') is True and selected in recipe.get('expected_test_ids',[]) and
        type(selected) is str and selected.startswith(r.e.PREFIX),'conduction_group_recipe')

def batch_ids(recipe,case_id):
    ids=sorted(recipe['bound_condition_ids'])
    need(len(ids)==len(set(ids))==468 and case_id in ids,'conduction_group_complete_inventory')
    start=(ids.index(case_id)//10)*10
    return ids[start:start+10]

def batch_valid(recipe,cases):
    need(type(cases) is list and len(cases) in (8,10) and len(cases)==len(set(cases)) and
        sorted(cases)==batch_ids(recipe,cases[0]),'conduction_group_declared_batch')

def binding_valid(path,spec,seal,*,expected_condition=None):
    binding=load(private(path))
    need(set(binding)=={'kind','schema_version','condition','primary_claim','capacity_ticket','ten_control_pointer'} and
        binding['kind']=='axone_conduction_group_slot_binding' and type(binding['schema_version']) is int and
        binding['schema_version']==1,'conduction_group_binding_schema')
    source=private(spec['source_root']);data=private(spec['data_root'])
    condition_path=control.checked_record(binding['condition']);config=load(condition_path);recipe=load(spec['protocol'])
    need(condition_path.is_relative_to(source) and (expected_condition is None or
        condition_path==Path(expected_condition).resolve(strict=True)),'conduction_group_condition_path')
    r.condition_valid(recipe,config,spec['test_id'],spec['memory_bytes'],spec['wall_seconds'])
    admitted,trees=r.recheck(source,spec['source_root_commit'],data,config,seal)
    original=r.source_condition(source,config);attempt=Path(spec['output']).name
    cpp=r.e.source_record(source,'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp')['canonical_lf_sha256']
    need(control.checked_record(binding['primary_claim'])==claims.existing(r.CLAIMS,original,trees,cpp,
        spec['source_root_commit'],attempt),'conduction_group_primary_claim')
    ticket=control.checked_record(binding['capacity_ticket'])
    need(ticket.is_relative_to(data/'Reservations/MainDisk') and load(ticket)['attempt_id']==attempt,
        'conduction_group_capacity_attempt')
    pool=DiskCapacity(config['capacity_policy']['registry_directory'])
    pool.admit(ticket,case_id=config['id'],root_commit=spec['source_root_commit'],storage_id=control.ARCHIVE,
        minimum_bytes=config['execution_limits']['maximum_primary_bytes']+control.GIB)
    need(binding['ten_control_pointer']==config['group_control_admission']['control_pointer'],
        'conduction_group_bound_control_pointer')
    control.checked_record(binding['ten_control_pointer'])
    return admitted,binding

def prepare_tickets(reservation,manifest,specifications,bindings,seal):
    need(set(bindings)==set(specifications),'conduction_group_binding_inventory')
    common.specifications_valid(specifications,manifest,_recipe_validator=recipe_valid)
    recipe=load(next(iter(specifications.values()))['protocol'])
    batch_valid(recipe,[w['case_id'] for w in manifest['workers']])
    directory=reservation.directory/'groups'/manifest['group_id'];extra={}
    for i,worker in enumerate(manifest['workers']):
        case=worker['case_id'];path=directory/('scientific-binding-'+str(i)+'.json')
        write(path,bindings[case]);binding_valid(path,specifications[case],seal)
        extra[case]={'scientific_binding':record(path)}
    return common._prepare_tickets(reservation,manifest,specifications,scope=SCOPE,schema_version=2,
        recipe_validator=recipe_valid,extra=extra)

def admit(path,*,main_condition,**args):
    source=Path(args['source_root']).resolve(strict=True)
    seal=r.h.load('conduction_group_admission_archive',source/r.e.SCRIPTS/'Seal-Server15Attempt.py');captured={}
    def check(ticket,recipe):
        spec={k:args[k] for k in ('source_root','source_root_commit','data_root','protocol','output','memory_bytes','wall_seconds')}
        spec['test_id']=args['selected_test_id']
        binding_path=control.checked_record(ticket['scientific_binding'])
        directory=Path(ticket['registry_directory'])/'groups'/ticket['group_id']
        need(binding_path.parent==directory,'conduction_group_binding_outside_registry')
        batch_valid(recipe,[w['case_id'] for w in load(directory/'manifest.json')['workers']])
        captured['control'],_=binding_valid(binding_path,spec,seal,expected_condition=main_condition);captured['path']=binding_path
    value=common._admit(path,**args,scope=SCOPE,schema_version=2,binding_validator=check)
    value.update(scientific_condition_admitted=True,scientific_execution_authorized=True,
        training_attested=False,classification_attested=False,control_admission=captured['control'])
    value['external_data_inputs']+=[dict(name='conduction_group_scientific_binding',**record(captured['path']))]
    return value
