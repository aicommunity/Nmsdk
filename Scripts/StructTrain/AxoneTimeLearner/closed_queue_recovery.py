"""Resume a terminal metadata authority; never release or repeat model claims."""
import copy
import json
import os
from pathlib import Path
import time
import uuid
import peer_main_pipeline_queue as q

PREVIOUS='f02524043ebde5ddd699bdcb5843dff7d31b5965'


def atomic(path,value,new=False,*,timeout=5.0):
    path=Path(path)
    raw=(json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
    q.need(len(raw)<=1024**2,'recovery_metadata_size_budget')
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with tmp.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    if new:
        os.rename(tmp,path)
        return
    deadline=time.monotonic()+timeout
    while True:
        try:
            os.replace(tmp,path)
            return
        except PermissionError as error:
            # Only known Windows sharing/access failures; never re-run payload work.
            if getattr(error,'winerror',None) not in (5,32,33) or time.monotonic()>=deadline:
                raise
            time.sleep(min(0.05,max(0,deadline-time.monotonic())))


def validate_prior(plan,prior,completed):
    q.need(prior.get('kind')=='axone_peer_main_dynamic_queue' and
        prior.get('queue_source_commit')=='174170e8c61427766897a4c3b658dc0b8ef3a3a1' and
        prior.get('scientific_producer_root')==q.SCIENCE_PRODUCER and prior.get('compiled_root_commit')==q.p.ROOT and
        prior.get('authority_implementation_commit')==PREVIOUS,'recovery_original_authority')
    q.need(prior.get('finished') is True and prior.get('complete') is False and
        all(prior.get(k) is False for k in ('models_executed_by_authority','training_repeated','original_g00_repeated')) and
        prior.get('maximum_nodes')==3 and prior.get('maximum_readers')==2,'recovery_terminal_scope')
    error=prior.get('error','')
    q.need('PermissionError: [WinError 5]' in error and 'os.replace(tmp,path)' in error and
        'peer-main-queue272-authority-n15-01' in error,'recovery_exact_metadata_failure')
    q.need(prior.get('reader_jobs')=={},'recovery_no_cached_live_readers')
    rows=prior['groups'];q.validate_rows(plan,rows)
    q.need(all(row['phase'] in ('complete','technical_closed','published') for row in rows),'recovery_no_live_or_partial_metadata')
    q.need([row['group_ordinal'] for row in rows if row['phase']=='technical_closed']==[6],'recovery_original_g06_technical_closure')
    closed={row['group_ordinal']:row for row in rows if row['phase']=='complete'}
    q.need(set(completed)==set(closed),'recovery_complete_finalizer_inventory')
    for group,row in closed.items():q.reader_closed(plan,group,row['execution_node'],completed[group],row['finalizer_owned_job'])
    row=next(row for row in rows if row['group_ordinal']==6)
    q.technical_closed(plan,6,row['execution_node'],row['technical_closure_evidence'],row['technical_closure_owned_job'])
    q.need(prior.get('native_retries_allowed') is False and prior.get('scientific_matrix_complete') is False,
        'recovery_preserve_technical_uncertainty')
    return True


def adopt(plan,prior,completed,*,producer,prior_record,admission_record):
    validate_prior(plan,prior,completed)
    q.need(q.reference(prior_record) and q.reference(admission_record),'recovery_input_records')
    q.need(type(producer) is str and len(producer)==40 and producer!=PREVIOUS,'recovery_actual_producer')
    state=copy.deepcopy(prior)
    state.pop('error')
    state.update(finished=False,complete=False,authority_implementation_commit=producer,
        predecessor_authority_implementation=PREVIOUS,predecessor=copy.deepcopy(prior_record),
        closed_authority_recovery_admission=copy.deepcopy(admission_record),
        original_terminal_error_preserved=True,metadata_recovery_only=True,
        metadata_protocol_producer=PREVIOUS,original_observation_deadline_preserved=True)
    return state
