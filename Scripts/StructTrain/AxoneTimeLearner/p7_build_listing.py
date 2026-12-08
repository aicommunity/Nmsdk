"""Read exact full P7 registration IDs from new bound files; no Native admission."""
import hashlib
import json

from Scripts.StructTrain.TimeLearner.gtest_full_names import parse_listing

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
INDEX=BASE+'window-batches-v1/index.json'
CONTROL=BASE+'window-control-v1/plan.json'
FULL='all-310-parents-v1'
PRIMARY='P7Windows/AxoneRobustnessWindowBatch.ExecutesEveryWholeDeclaredConditionOnItsFrozenParent/'
ENGINEERING='P7Control/AxoneRobustnessWindowControl.ReplaysOneWholeFrozenParentBatch/'
ALIASES=['serial_0',*['parallel_'+str(i) for i in range(10)]]
FILTER='--gtest_filter=P7Windows/*:P7Control/*'


def need(value,reason):
    if not value:raise ValueError('p7_build_listing_'+reason)


def record(name,raw):
    return dict(workspace_path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def model_ids():
    from bind_robustness_batches import expected_parents
    return set(expected_parents())


def plan(specification,load):
    """Verify all task records and select the already-declared largest control.

    This registration check does not verify physical parents, native recipes or
    scientific input semantics; their existing full admission stays mandatory.
    """
    need(specification['kind']=='axone_full_bound_p7_listing' and specification['schema_version']==1,
         'explicit_listing_mode')
    need(specification['index_record']['workspace_path']==INDEX and
         specification['control_plan_record']['workspace_path']==CONTROL,'declared_selector_paths')
    seen={}
    def declared(ref):
        name=ref['workspace_path']
        need(type(name) is str and name.startswith(BASE) and ':' not in name and '\\' not in name and
             all(p not in ('','.','..') for p in name.split('/')),'relative_record_path')
        raw=load(name)
        need(type(raw) is bytes and 0<len(raw)<=1024**2 and b'\r' not in raw and record(name,raw)==ref,
             'declared_file_bytes')
        if name in seen:need(seen[name]==ref,'inconsistent_record')
        seen[name]=dict(ref)
        return json.loads(raw)
    index=declared(specification['index_record']);control=declared(specification['control_plan_record'])
    need(index['kind']=='axone_robustness_runtime_index' and index['schema_version']==1 and
         index['runtime_execution_allowed'] is True and index['scope']==FULL and
         type(index['model_count']) is int and index['model_count']==310 and
         type(index['task_count']) is int and index['task_count']==16740 and
         type(index['shards']) is list and len(index['shards'])==66,'full_bound_scope')
    reference=index.get('accounted_parent_catalog')
    need(type(reference) is dict and reference.get('kind')=='axone_accounted_frozen_parent_catalog_reference' and
         reference.get('schema_version')==1 and reference.get('parent_count')==310 and
         reference.get('complete_numeric_parent_count')==300 and reference.get('partial_numeric_parent_count')==10 and
         reference.get('p6_full_numeric_completion') is False,'accounted_parent_scope_not_full_numeric')
    need(control['kind']=='axone_robustness_window_control_plan' and control['schema_version']==1 and
         control['runtime_execution_allowed'] is True and control['engineering_only'] is True and
         control['primary_scientific_replicates']==0 and control['case_ids']==ALIASES and
         control['parallel_workers']==10 and control['source_scope']==FULL and
         control['source_model_count']==310 and control['source_task_count']==16740 and
         control['source_index_record']==specification['index_record'] and
         control['selection_rule']=='maximum_samples_then_windows_then_case_id','full_control_scope')
    ids=[];largest=None;largest_record=None
    for ordinal,ref in enumerate(index['shards']):
        need(ref['workspace_path']==BASE+f'window-batches-v1/shards/shard{ordinal:03d}.json','ordered_shards')
        shard=declared(ref)
        need(shard['kind']=='axone_robustness_runtime_task_shard' and shard['schema_version']==1 and
             type(shard['tasks']) is list and 0<len(shard['tasks'])<=256,'bounded_shard')
        for task in shard['tasks']:
            name=task['id'];need(task['record']['workspace_path']==BASE+'window-batches-v1/conditions/'+name+'.json',
                                  'task_record_path')
            value=declared(task['record'])
            need(value['kind']=='axone_robustness_window_batch_configuration' and value['schema_version']==1 and
                 value['runtime_execution_allowed'] is True and value['id']==name and
                 value['model_id']==name.rsplit('__',1)[0] and
                 value.get('accounted_parent_catalog')==index.get('accounted_parent_catalog') and
                 ('accounted_parent_catalog' in value)==('accounted_parent_catalog' in index), 'task_identity')
            need(type(value['samples']) is int and 0<value['samples']<=600000 and
                 type(value['root_windows']) is int and 0<value['root_windows']<=value['samples'],'whole_batch_budget')
            ids.append(name);candidate=(value['samples'],value['root_windows'],name)
            if largest is None or candidate>largest:largest=candidate;largest_record=task['record']
    expected=sorted(model+f'__batch{i:03d}' for model in model_ids() for i in range(54))
    need(len(expected)==16740 and ids==expected,'exact_310_by_54_ids')
    need(control['controlled_condition_id']==largest[2] and control['condition_record']==largest_record and
         control['samples_per_case']==largest[0] and control['windows_per_case']==largest[1] and
         control['same_physical_run_id_for_all_aliases']==largest[2],'maximum_whole_control')
    scientific=[PRIMARY+name for name in ids];engineering=[ENGINEERING+name for name in ALIASES]
    return dict(filter=FILTER,scientific_ids=scientific,control_ids=engineering,
                source_records=[seen[name] for name in sorted(seen)],index_record=specification['index_record'],
                control_plan_record=specification['control_plan_record'],parent_evidence_admission_performed=False)


def audit(text,selected):
    names=parse_listing(text)
    expected=selected['scientific_ids']+selected['control_ids']
    need(len(names)==len(expected) and set(names)==set(expected),'linked_exact_bound_ids')
    raw=(json.dumps(sorted(names),separators=(',',':'))+'\n').encode()
    return dict(complete=True,scientific_cases=16740,control_cases=11,total_cases=16751,
                exact_inventory_sha256=hashlib.sha256(raw).hexdigest(),
                listing_filter_only=True,test_bodies_executed=False,parent_evidence_admission_performed=False,
                scientific_P7_admitted=False)
