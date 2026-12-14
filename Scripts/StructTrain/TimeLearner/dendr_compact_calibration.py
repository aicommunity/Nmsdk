"""Measured phase admission for Cal of the named unchanged short model only."""
from .native_evidence import load,require
from .external_archive import resolve
CONDITION='dtl2_classic_span25_c1000pf_ns_canonical_b512_b'
BASELINE='cal-dtl2_classic_span25_c1000pf_ns_canonical_b128_b-f2000-20261210-a1'
BASELINES={CONDITION:(BASELINE,'dtl2_classic_span25_c1000pf_ns_canonical_b128_b')}
BASELINES.update({f'dtl2_classic_span25_c1000pf_rs_canonical_b{n}_b':
    ('cal-dtl2_classic_span25_c1000pf_rs_canonical_b2048_b-f2000-q20261210-a1-worker4',
     'dtl2_classic_span25_c1000pf_rs_canonical_b2048_b') for n in (128,512)})
INITIAL_REVISION='653095b85077542aca8923c60a6e066116ea54b1c1019a5ca521337e4ddefcf3'
GIB=1024**3
def admission(context,previous):
    require(previous['condition_id'] in BASELINES,'compact_Cal_named_conditions_only')
    root=context.checked();pub=root/'runs'/BASELINES[previous['condition_id']][0]
    refs={n:load(pub/(n+'.json.archive.json')) for n in ('terminal','scientific-result')}
    terminal=load(resolve(refs['terminal'],context));result=load(resolve(refs['scientific-result'],context))
    return measured(previous,terminal,result,refs)
def measured(previous,terminal,result,refs):
    require(previous['condition_id'] in BASELINES and previous['frequency_hz']==2000 and
        previous['scientific_trains']==1 and previous['full_source_join_verified'] and
        previous['actual_model_revision']==result['selected_model_revision'], 'compact_Cal_requires_same_short_model_revision')
    require(terminal['execution']=='completed' and terminal['validity']=='valid' and
        result['condition_id']==BASELINES[previous['condition_id']][1] and
        result['frequency_hz']==2000 and result['physical_windows']==17 and
        result['threshold_proposal_status']=='nonseparable' and result['original_Train_changed'] is False,
        'compact_Cal_requires_closed_same_graph_baseline')
    v=terminal['publication']['packing']['verification'];r=terminal['publication']['restoration']
    require(v['all_original_bytes_verified'] and r['source_archive_modified'] is False and
        r['archive_members_verified']==v['files'],'compact_Cal_baseline_not_restored')
    peaks=[]
    for row in result['native_resources']:
        u=row['usage'];events=dict(l.split() for l in u['kernel_values']['memory.events'].splitlines())
        require(u['schema_version']==2 and u['includes_observer'] and u['observer_kept_cgroup_alive'] and
            u['control_group']==u['collector_control_group'] and events['oom']==events['oom_kill']=='0',
            'compact_Cal_unbound_or_OOM_baseline')
        peaks.append(int(u['kernel_values']['memory.peak']))
    parent=int(terminal['controller_resources']['memory.peak'])
    require(len(peaks)==3 and min(peaks)>0 and parent>0 and max(peaks)*1.5<=2*GIB and parent*1.5<=2*GIB,
        'compact_Cal_peaks_exceed_reserved_limits')
    return dict(native_memory_bytes=2*GIB,controller_memory_bytes=2*GIB,worker_memory_bytes=4*GIB,
        reserve_factor=1.5,baseline=refs,native_peak_bytes=max(peaks),controller_peak_bytes=parent,
        condition_id=previous['condition_id'],selected_model_revision=result['selected_model_revision'])
