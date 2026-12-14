"""Explicit MINIPC activity profile; default AQUA/probe admission is unchanged."""
from pathlib import Path
import p8_activity_case_archive as base
from p8_peer_closed_transport import read,record

OWNER,NATIVE,FP=base.OWNER,base.NATIVE,base.FP
actor=base.actor


def validate_profile(policy):
    base.need(policy['activity_peer_profile']=='MINIPC_original691_activity_v1' and
        policy['Native_allowed'] is policy['models_allowed'] is policy['new_claims_allowed'] is
        policy['new_tickets_allowed'] is policy['new_reservations_allowed'] is False,'explicit_model_free_MINIPC_consumer_profile')
    return True


def require_profile():return validate_profile(read(Path(__file__).parent/'protocol.json'))


def bindings(path,*,trusted_record=None):
    require_profile();value=base.bindings(path,trusted_record=trusted_record,execution_node='MINIPC')
    base.need(value.get('profile','activity_TrainCal')=='activity_TrainCal','peer_profile_is_science_not_diagnostic_probe')
    return value


def immutable_scope(primary,expected,*,diagnostic_probe=False):
    require_profile();base.need(diagnostic_probe is False,'no_MINIPC_probe_as_activity_science')
    first,specification=base.immutable_scope(primary,expected,diagnostic_probe=False,execution_node='MINIPC')
    audit_capacity_rpc(primary,first,expected['admission'])
    return first,specification


def validate_capacity_exchange(admission,owner,readback,request,response,ready,request_record,response_record,ready_record,
                               *,service_root,expected_ready_record,role):
    base.need(role in ('qualification','dispatch'),'explicit_capacity_exchange_role')
    base.need(request['kind']=='axone_activity50_capacity_request' and request['schema_version']==1 and
        request['execution_node']=='MINIPC' and request['role']==role and request['requester']==owner and
        request['case_id']==admission['case_id'] and request['attempt_id']==admission['attempt_id'] and
        request['physical_execution_sha256']==admission['physical_execution_sha256'] and
        request['ticket_record']=={k:admission['capacity_ticket'][k] for k in ('bytes','sha256')} and
        request['configuration_record']=={k:admission['runtime_case'][k] for k in ('bytes','sha256')},'exact_capacity_request')
    base.need(ready_record==expected_ready_record==response['service_ready_record'] and
        ready['producer_root']==response['producer_root']==service_root and
        ready['kind']=='axone_activity50_capacity_service_ready' and admission['case_id'] in ready['case_ids'] and
        ready['Native_allowed'] is ready['models_allowed'] is ready['claims_change_allowed'] is
        ready['new_reservations_allowed'] is False,'independently_pinned_read_only_capacity_service')
    base.need(response['kind']=='axone_activity50_capacity_response' and response['request_id']==request['request_id'] and
        response['case_id']==admission['case_id'] and response['request_record']==request_record and
        response['active'] is response['permanent_claim_absent'] is True and response['allocation_state']=='reserved' and
        response['Native_executed'] is response['models_executed'] is response['claims_changed'] is
        response['new_reservations_created'] is False,'fresh_actual_reserved_reply_not_execution_authority')
    base.need({k:readback['request'][k] for k in ('bytes','sha256')}==request_record and
        {k:readback['response'][k] for k in ('bytes','sha256')}==response_record and
        response['actual_active_admission']==readback['actual_active_admission'] and
        all(response['actual_active_admission'][k]==admission['central_capacity_admission'][k] for k in ('ticket','ticket_record')),
        'same_original691_allocation_and_exact_wire_bytes')
    return True


def audit_capacity_rpc(primary,first,admission):
    primary=Path(primary);policy=read(Path(__file__).parent/'protocol.json')
    paths={name:primary/'capacity-rpc'/(name+'.json') for name in ('request','response','service-ready')}
    return validate_capacity_exchange(admission,first['original_coordinator'],first['fresh_central_capacity_readback'],
        read(paths['request']),read(paths['response']),read(paths['service-ready']),
        record(paths['request']),record(paths['response']),record(paths['service-ready']),
        service_root=policy['activity_peer_capacity_service_root'],expected_ready_record=policy['activity_peer_capacity_ready_record'],role='dispatch')


def terminal(primary):
    binding=bindings(Path(primary)/'activity-binding.json')
    expected=next(r for r in binding['cases'] if r['attempt_id']==Path(primary).name)
    immutable_scope(primary,expected)
    return base.terminal(primary,execution_node='MINIPC',peer_wrapper=True)
