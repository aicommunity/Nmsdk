"""Bind only the ten declared missing tails to the coordinator's real jobs."""
from pathlib import Path
import retained_main_runtime_contract as contract
SCOPE='retained_main_missing_tails_ten_workers_v1'
INDEX='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6/retained-main-continuation-v1/index.json'

def recipe_valid(recipe,selected):
    contract.need(recipe.get('kind')=='axone_retained_main_p6_continuation_index'and
        recipe.get('condition_count')==10 and recipe.get('total_new_presentations')==547 and
        type(recipe.get('configurations'))is list and len(recipe['configurations'])==10,'group_frozen_index')
    ids=[Path(r['workspace_path']).stem for r in recipe['configurations']]
    contract.need(len(set(ids))==10 and selected in [contract.PREFIX+i for i in ids],'group_exact_missing_tail_case')

def prepare_tickets(reservation,manifest,specifications):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    contract.need(len(manifest['workers'])==10,'group_ten_live_workers')
    return common._prepare_tickets(reservation,manifest,specifications,scope=SCOPE,schema_version=1,recipe_validator=recipe_valid)

def admit(ticket,**args):
    from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
    contract.need(args['source_root_commit']==contract.ROOT and args['memory_bytes']==1024**3 and
        Path(args['protocol']).resolve(strict=True)==(Path(args['source_root'])/INDEX).resolve(strict=True),'group_exact_kernel_index')
    value=common._admit(ticket,**args,scope=SCOPE,schema_version=1,binding_validator=lambda t,r:recipe_valid(r,args['selected_test_id']))
    # Claims, numerical qualification, every external input and the original
    # limits are independently verified by the worker before calling this.
    value.update(scientific_execution_authorized=True,new_training_authorized=False,calibration_authorized=False)
    return value
