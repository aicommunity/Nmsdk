"""Independent primary-data checks for the prepared arbor attachment study."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import math

OLD_COLUMNS=('tick','time','source','path1','path2','soma1','soma2','lt_input','neuron_output')


def require(value,reason):
    if not value:
        raise RuntimeError(reason)


def pulse_events(values,threshold=.5):
    events=[]
    start=None
    peak=None
    for tick,value in enumerate(values):
        require(math.isfinite(value),'nonfinite_attachment_signal')
        if value>threshold:
            if start is None:
                start=tick
                peak=value
            else:
                peak=max(peak,value)
        elif start is not None:
            events.append({'onset_tick':start,'end_tick':tick,'peak':peak,'right_censored':False})
            start=None
    if start is not None:
        events.append({'onset_tick':start,'end_tick':len(values)-1,'peak':peak,'right_censored':True})
    return events


def read_window(raw,columns=OLD_COLUMNS):
    parser=csv.DictReader(io.StringIO(raw.decode('utf-8'),newline=''))
    require(parser.fieldnames==list(columns),'attachment_csv_columns_changed')
    rows=[]
    for index,row in enumerate(parser):
        require(set(row)==set(columns) and None not in row.values(),'attachment_csv_ragged_row')
        require(row['tick']==str(index),'attachment_csv_tick_gap_or_duplicate')
        values={name:float(row[name]) for name in columns}
        require(all(math.isfinite(value) for value in values.values()),'attachment_csv_nonfinite_sample')
        require(abs(values['time']-index/2000)<=1e-12,'attachment_csv_clock_changed')
        require(values['source'] in (0.,1.),'attachment_source_not_declared_binary_pulse')
        rows.append(values)
    require(len(rows)==601,'attachment_csv_window_incomplete')
    source=pulse_events([row['source'] for row in rows])
    require(source==[{'onset_tick':20,'end_tick':22,'peak':1.,'right_censored':False},
                     {'onset_tick':180,'end_tick':182,'peak':1.,'right_censored':False}],
            'attachment_actual_source_packet_changed')
    return rows


def check_additional(raw,old_raw,ports):
    rows=read_window(raw,('tick','time','source',*ports))
    old=read_window(old_raw)
    for extra,original in zip(rows,old):
        require(all(extra[key]==original[key] for key in ('tick','time','source')),'attachment_additional_clock_or_source_mismatch')
    return {port:pulse_events([row[port] for row in rows]) for port in ports}


def check_identity(identity,canonical_sha256):
    require(identity.get('kind')=='semantic_model_identity' and identity.get('schema_version') in (1,2) and
            identity.get('valid') is True and identity.get('diagnostics')==[] and
            identity.get('canonical_encoding')=='length-framed-utf8-binary64-v1','attachment_identity_not_valid')
    model=identity['model']
    require(model.get('schema_version')==identity['schema_version'] and type(model.get('nodes')) is list and
            model['nodes'] and type(model.get('bindings')) is list and type(model.get('caches')) is list,
            'attachment_identity_schema_changed')
    require(canonical_sha256(model)==identity['sha256'],'attachment_identity_digest_not_independent')
    return model


def check_unchanged_window(before_raw,after_raw,require_equal=False):
    before,after=read_window(before_raw),read_window(after_raw)
    equal=before_raw==after_raw
    if require_equal:
        require(equal,'attachment_rollback_changed_actual_samples')
    changed={name:sum(a[name]!=b[name] for a,b in zip(before,after)) for name in OLD_COLUMNS[2:]}
    return {'byte_equal':equal,'samples':601,'changed_sample_counts':changed,
            'before_sha256':hashlib.sha256(before_raw).hexdigest(),'after_sha256':hashlib.sha256(after_raw).hexdigest()}


def read_control(raw):
    value=json.loads(raw)
    require(value.get('kind')=='axone_tree_attachment_check' and value.get('schema_version')==1 and
            value.get('training_performed') is False and type(value.get('status')) is int and
            value['status'] in (0,2,3,4),'attachment_control_not_terminal')
    require(type(value.get('tree_identity_revoked')) is bool and type(value.get('rollback_verified')) is bool,
            'attachment_control_missing_authority_outcome')
    if value['status']==0:
        require(value['tree_identity_revoked'] is False and value['rollback_verified'] is False,
                'attachment_rejection_claims_a_committed_epoch')
    elif value['status']==2:
        require(value['tree_identity_revoked'] is True and value['rollback_verified'] is False,
                'attachment_applied_epoch_missing')
    elif value['status']==3:
        require(value['tree_identity_revoked'] is True and value['rollback_verified'] is True and
                value['before_identity']==value['after_identity'] and
                value['before_network_identity']==value['after_network_identity'],
                'attachment_rollback_not_complete_readback')
    else:
        require(value['tree_identity_revoked'] is True and value['rollback_verified'] is False,
                'attachment_inconsistent_claims_restoration')
    return value
