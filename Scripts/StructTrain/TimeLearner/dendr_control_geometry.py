"""Explain the existing basin-presence decision from its six retained traces."""
import hashlib
from pathlib import Path

from .native_evidence import require,number
from .matched_omission_evidence import _trace
from .matched_omission_portable import audit_portable_matched_evidence
from .declared_window_basin_evidence import _extrema,_presence


def analyze(record,native_root):
    native_root=Path(native_root).resolve(strict=True);portable=record['native_group']
    spec=portable['specification'];logical=record['logical_request'];traces=portable['traces'];raw={}
    require(len(traces)==6 and logical['input_index']==0 and logical['routing']=='branch_solo_burst',
        'control_geometry_only_declared_first_group')
    for t in traces:
        relative=Path(t['relative_path'])
        require(not relative.is_absolute() and '..' not in relative.parts,'control_geometry_primary_scope')
        p=native_root/relative;require(p.resolve(strict=True).is_relative_to(native_root) and not p.is_symlink(),
            'control_geometry_primary_alias')
        value=p.read_bytes();require(len(value)==t['bytes'] and hashlib.sha256(value).hexdigest()==t['sha256'],
            'control_geometry_primary_digest_changed');raw[t['relative_path']]=value
    audit=audit_portable_matched_evidence(portable,raw)
    group=dict(group_id=record['group_id'],source_pattern_sha256=spec['pattern_hash'],assigned_input=0,
        assigned_channel=spec['channel'],physical_channel_paths=spec['physical_channel_paths'],policy=portable['policy'])
    decoded=[]
    for i,t in enumerate(traces):
        decoded.append(_trace(t['native_evidence'],dict(path=t['relative_path'],presented_ordinals=t['presented_ordinals'],
            sha256=t['sha256']),raw[t['relative_path']],group,i,expected_input_id=logical['input_id']))
    geometry=record['selection']['geometry'];require(geometry is not None,'control_geometry_no_saved_geometry')
    channel=spec['channel'];minimum=number(spec['minimum_amplitude']);reports=[]
    for ci,candidate in enumerate(geometry['candidates']):
        left=candidate['left']['last_sample'];right=candidate['right']['first_sample']
        for omitted,trace in enumerate(decoded[1:-1]):
            values=[number(number(v)-trace['baseline'][channel]) for v in trace['raws'][channel]]
            extrema=_extrema(values);state=_presence(extrema,left,right,len(values),minimum)
            require(state==candidate['controls'][omitted],'control_geometry_saved_presence_not_reproduced')
            maxima=[];interior=[];causes=[]
            for e in extrema:
                if not(e['high'] and e['last']>=left and e['first']<=right):continue
                row=dict(first_sample=e['first'],last_sample=e['last'],amplitude=e['value'],
                    time=trace['times'][e['first']],plateau_end=trace['times'][e['last']],record_edge=e['edge'])
                if e['first']==0 and e['last']==len(values)-1:
                    row['role']='whole_record_plateau'
                    if e['value']>=minimum:causes.append('whole_record_plateau_at_or_above_minimum')
                elif e['edge'] or e['first']<=left or e['last']>=right:
                    row['role']='boundary_intersection';causes.append('record_edge_or_basin_boundary_intersection')
                else:
                    row['role']='interior';interior.append(row)
                    if e['value']<minimum:causes.append('interior_maximum_below_minimum')
                maxima.append(row)
            if len(interior)>1:causes.append('multiple_interior_maxima')
            require((state=='unknown')==bool(causes),'control_geometry_explanation_does_not_match_rule')
            reports.append(dict(candidate_index=ci,omitted_input=omitted,recomputed_presence=state,
                left_sample=left,right_sample=right,left_time=trace['times'][left],right_time=trace['times'][right],
                minimum_amplitude=minimum,overlapping_maxima=maxima,interior_maximum_count=len(interior),
                unknown_causes=causes))
    return dict(kind='dendr_timelearner2_basin_control_geometry_replay',schema_version=1,
        raw_CSV_files=len(raw),native_model_calls=0,existing_portable_group_replay=audit,
        all_saved_control_decisions_reproduced=True,decisions=reports,
        changed_rule=False,changed_declared_window=False,new_training_or_convergence_assessment=False)
