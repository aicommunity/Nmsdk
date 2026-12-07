"""A closed compilation is separate from the failed auxiliary exit observer."""
import json
from pathlib import Path

ROOT='ae208e3474da72f928e032abf939c2508440160b'
CREATION='134411301137252036'
EXIT='134411416650157259'
JOB='Local\\AxoneWorker-a6f24669-8e49-42e4-9bc5-805d79560b44'


def need(condition, reason):
    if not condition:
        raise ValueError('sdk333_closed_audit_'+reason)


def read(path):
    path=Path(path)
    need(0<path.stat().st_size<=1024**2,'metadata_size')
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'duplicate_json_key')
            result[key]=value
        return result
    def invalid(value):
        raise ValueError('sdk333_closed_audit_nonfinite_json')
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=invalid)


def linked_ids(raw):
    need(0<len(raw)<=1024**2,'inventory_size')
    ids,suite=set(),None
    for line in raw.decode().splitlines():
        if line and not line.startswith(' ') and line.split('#',1)[0].strip().endswith('.'):
            suite=line.split('#',1)[0].strip()[:-1]
        elif suite and line.startswith('  ') and line.strip():
            item=suite+'.'+line.strip().split()[0]
            need(item not in ids,'duplicate_linked_id')
            ids.add(item)
    need(bool(ids),'empty_inventory')
    return ids


def validate(records,required,selected,ids,actual_source):
    owner,controller,observer,job,identity,request,built=(records[key] for key in
        ('owner','controller','observer','job','identity','request','built'))
    need(owner['finished'] is True and owner['complete'] is False and owner['models_executed'] is False,
         'original_negative_owner_required')
    need('assert natural(job) and state[\'build_result\'][\'complete\'] and state[\'auxiliary_observer\'][\'complete\']' in owner['error']
         and owner['error'].rstrip().endswith('AssertionError'),'unexpected_owner_failure')
    need(controller['finished'] is True and controller['complete'] is True and controller['full_sdk_compiled'] is True
         and controller['models_executed'] is False and controller['physical_tests_executed']==0
         and controller['compiled_root']==ROOT and controller['build_profile_returncode']==0
         and controller['required_linked_inventory']==351 and controller['targeted_native_count']==7
         and controller['all_eight_reference_sources_unchanged'] is True,'build_controller')
    need(owner['build_owned_job']==job and owner['build_result']==controller and owner['auxiliary_observer']==observer,
         'owner_evidence_disagrees')
    need(job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0
         and job['all_processes_closed'] is True and job['descendants_terminated'] is False
         and job['child_resumed'] is True and job['job_pids_after_main_signal']==[]
         and job['descendants_at_main_exit']==[] and job['job_name']==JOB,'whole_job_not_natural_closed')
    need(identity['pid']==13540 and identity['creation_filetime']==job['process_times']['creation_filetime']==CREATION
         and job['process_times']['exit_filetime']==EXIT and identity['job_name']==JOB
         and identity['suspended_until_limits_applied'] is True,'actual_build_identity')
    need(request['job_name']==JOB and request['memory_bytes']==8*1024**3 and request['maximum_processes']==64
         and request['maximum_wall_seconds']==21600 and request['arguments']==['--build'],'original_limits')
    need(observer['finished'] is True and observer['complete'] is False
         and 'incomplete_windows_job_membership' in observer['error']
         and 'native_evidence.EvidenceError: incomplete_windows_job_membership' in observer['error']
         and observer['strict_membership_requeries']==0,'unexpected_observer_failure')
    need(len(observer['auxiliaries'])==491 and all(row['job_membership_verified'] is True
         and row['query_handle_retained'] is True and 'same_handle_exit_times' not in row
         for row in observer['auxiliaries']),'auxiliary_unknowns_changed')
    need(built['completed'] is True and built['error'] is None
         and all(built[key]==0 for key in ('configure_exit','build_exit','deployment_exit'))
         and built['preflight_exits']==[dict(target='Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj',exit_code=0)],
         'actual_build_commands_failed')
    need(len(required)==351 and len(selected)==len(set(selected))==7 and set(selected)<=set(required)
         and set(required)<=ids and controller['targeted_native_test_ids']==sorted(selected),'linked_inventory_incomplete')
    need(actual_source==controller['source_before'] and actual_source['root']['head']==ROOT,'source_changed')
    return dict(compile_link_deploy_attested=True,whole_build_job_naturally_closed=True,
                original_owner_complete=False,original_auxiliary_observer_complete=False,
                individual_auxiliary_same_handle_exit_attested=False,auxiliary_exit_times_status='unknown',
                auxiliary_memberships_observed=491,required_linked_ids=351,targeted_gain_conditions=7,
                models_executed=False,scientific_execution_attested=False,runtime_artifact_admission_complete=False)
