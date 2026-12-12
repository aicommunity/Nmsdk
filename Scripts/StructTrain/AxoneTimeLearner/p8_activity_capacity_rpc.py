"""Bounded file RPC for fresh central capacity reads; never scientific admission."""
import json
from pathlib import Path
import time
import uuid

from p8_peer_closed_transport import read,record,save

SERVICE_RELATIVE='Controls/p8-activity50-capacity714-01'


def need(condition,reason):
    if not condition:raise ValueError('p8_activity_capacity_rpc_'+reason)


def request_active(root,admission,owner,*,service_root,role,maximum_wait_seconds=120):
    """One request, no resend. The peer still owns every execution gate."""
    need(role in ('qualification','dispatch') and 1<=maximum_wait_seconds<=300,'explicit_role_and_bounded_wait')
    root=Path(root);service=root/SERVICE_RELATIVE;ready=read(service/'service-ready.json')
    need(ready['producer_root']==service_root and ready['kind']=='axone_activity50_capacity_service_ready' and
        ready['Native_allowed'] is ready['models_allowed'] is ready['claims_change_allowed'] is
        ready['new_reservations_allowed'] is False and admission['case_id'] in ready['case_ids'],
        'exact_model_free_central_service')
    request_id=uuid.uuid4().hex;path=service/'requests'/(request_id+'.json')
    message=dict(kind='axone_activity50_capacity_request',schema_version=1,request_id=request_id,
        execution_node='MINIPC',role=role,case_id=admission['case_id'],attempt_id=admission['attempt_id'],
        physical_execution_sha256=admission['physical_execution_sha256'],
        ticket_record={k:admission['capacity_ticket'][k] for k in ('bytes','sha256')},
        configuration_record={k:admission['runtime_case'][k] for k in ('bytes','sha256')},requester=owner)
    save(path,message);request_record=record(path);response=service/'responses'/(request_id+'.json')
    deadline=time.monotonic()+maximum_wait_seconds
    while True:
        if response.is_file():
            try:reply=read(response,65536)
            except (OSError,ValueError):reply=None
            if reply is not None:
                need(reply['kind']=='axone_activity50_capacity_response' and reply['request_id']==request_id and
                    reply['producer_root']==service_root and reply['request_record']==request_record and
                    reply['case_id']==admission['case_id'] and reply['service_ready_record']==record(service/'service-ready.json'),
                    'response_bound_to_this_exact_request_and_service')
                need(reply['Native_executed'] is reply['models_executed'] is reply['claims_changed'] is
                    reply['new_reservations_created'] is False,'read_only_capacity_reply')
                need(reply['active'] is True and reply['allocation_state']=='reserved' and reply['permanent_claim_absent'] is True,
                    'fresh_active_original_allocation:'+str(reply.get('error')))
                a=reply['actual_active_admission'];wanted=admission['central_capacity_admission']
                need(all(a[k]==wanted[k] for k in ('ticket','ticket_record')),'same_original_ticket_not_replacement')
                return dict(complete=True,request=dict(path=str(path),**request_record),response=dict(path=str(response),**record(response)),
                    actual_active_admission=a,allocation_state='reserved',permanent_claim_absent=True,
                    new_reservations_created=False,scientific_execution_authority_attested=False)
        need(time.monotonic()<deadline,'response_timeout_no_automatic_resend_or_model_retry')
        time.sleep(.5)
