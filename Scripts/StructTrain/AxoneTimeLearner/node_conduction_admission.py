"""P1-specific scientific binding around unchanged live Windows Job checks."""
from pathlib import Path
import node_conduction_execution as x


def recipe_valid(recipe,selected):
    x.need(recipe['kind']=='axone_conduction_operating_envelope_runtime_contract' and
        recipe['protocol_id']=='P1-operating-envelope-runtime-v1' and recipe['runtime_execution_allowed'] is True and
        len(recipe['expected_test_ids'])==468 and selected in recipe['expected_test_ids'],'node_p1_frozen_recipe')


def prepare(reservation,manifest,specifications,bindings,group,data):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import record,write
    x.need(set(bindings)==set(specifications),'node_p1_binding_inventory')
    directory=reservation.directory/'groups'/manifest['group_id'];extra={}
    for i,worker in enumerate(manifest['workers']):
        case=worker['case_id'];row=next(r for r in group['slots'] if r['case_id']==case)
        value=bindings[case];path=directory/('scientific-binding-'+str(i)+'.json');write(path,value)
        x.scientific_binding(data,path,group=group,case_id=case,attempt_id=row['attempt_id'])
        extra[case]=dict(scientific_binding=record(path))
    return common._prepare_tickets(reservation,manifest,specifications,scope=x.SCOPE,schema_version=2,
        recipe_validator=recipe_valid,extra=extra)


def admit(path,*,group,data,**args):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load,record
    captured={}
    def check(ticket,recipe):
        recipe_valid(recipe,args['selected_test_id']);r=ticket['scientific_binding'];p=Path(r['path']).resolve(strict=True)
        x.need(record(p)==r and p.parent==Path(ticket['registry_directory'])/'groups'/ticket['group_id'],
            'node_p1_live_scientific_binding_changed')
        row=next(v for v in group['slots'] if v['case_id']==ticket['case_id'])
        config,value=x.scientific_binding(data,p,group=group,case_id=row['case_id'],attempt_id=row['attempt_id'])
        x.need(config['selected_test_id']==args['selected_test_id'] and config['execution_limits']['native_memory_bytes']==args['memory_bytes'] and
            config['execution_limits']['native_wall_seconds']==args['wall_seconds'],'node_p1_live_limits_or_test_changed')
        captured['path']=p
    value=common._admit(path,**args,scope=x.SCOPE,schema_version=2,binding_validator=check)
    value.update(scientific_condition_admitted=True,scientific_execution_authorized=True,
        central_database_rechecked_by_this_node=False,central_immutable_claim_snapshot_verified=True,
        learning_authorized=False,classification_authorized=False)
    value['external_data_inputs'].append(dict(name='p1_scientific_binding',**record(captured['path'])))
    return value
