"""Bind new P6 first executions to actual owned jobs; no old g00 retry API."""
from pathlib import Path
import peer_main_evaluation as p
SCOPE='peer_main_unstarted_ten_workers_v1'
INDEX=p.BASE+'P6/main-axone-evaluation-index.json'
def recipe_valid(recipe,selected):
    p.need(recipe.get('kind')=='axone_main_evaluation_index'and recipe.get('runtime_execution_allowed')is True and
        type(recipe.get('configurations'))is dict and len(recipe['configurations'])==260,'group_frozen_260_index')
    ids=sorted(recipe['configurations']);p.need(selected.startswith(p.PREFIX)and selected[len(p.PREFIX):]in ids[10:],'group_no_original_g00')
def prepare_tickets(reservation,manifest,specifications):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    p.need(len(manifest['workers'])==10,'group_exact_ten_workers')
    return common._prepare_tickets(reservation,manifest,specifications,scope=SCOPE,schema_version=1,recipe_validator=recipe_valid)
def admit(ticket,**args):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    p.need(args['source_root_commit']==p.ROOT and args['memory_bytes']==1024**3 and args['wall_seconds']==86400 and
        Path(args['protocol']).resolve(strict=True)==(Path(args['source_root'])/INDEX).resolve(strict=True),'group_exact_profile')
    value=common._admit(ticket,**args,scope=SCOPE,schema_version=1,binding_validator=lambda t,r:recipe_valid(r,args['selected_test_id']))
    value.update(scientific_execution_authorized=True,new_training_authorized=False,original_g00_retry_authorized=False)
    return value
