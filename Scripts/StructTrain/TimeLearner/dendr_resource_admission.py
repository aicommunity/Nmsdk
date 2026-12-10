"""Finite admission from all eight real F resource pilots; no model calls."""
from .native_evidence import load,require
from .external_archive import resolve

GIB=1024**3


def build_admission(references,context):
    context.checked()
    expected={'dtl2_'+method+'_span480_c'+cap+'pf_'+norm+'_canonical_b2048_f'
        for method in ('classic','branch') for cap in ('1000','25') for norm in ('ns','rs')}
    require(len(references)==8,'resource_admission_requires_eight_pilots')
    observed=set();rows=[]
    for ref in references:
        p=load(resolve(ref,context))
        require(p['kind']=='dendr_timelearner2_resource_pilot_result' and p['schema_version']==1 and
            p['execution']=='completed' and p['validity']=='valid' and p['scientific_trains']==1 and
            p['condition_id'] in expected and p['condition_id'] not in observed and
            p['frequency_hz']==(20000 if '_c25pf_' in p['condition_id'] else 2000),
            'resource_admission_profile_not_completed')
        observed.add(p['condition_id']);publication=p['publication'];v=publication['packing']['verification']
        require(v['all_original_bytes_verified'] and publication['restoration']['source_archive_modified'] is False and
            publication['restoration']['archive_members_verified']==v['files'],'resource_admission_full_source_not_retained')
        natives=p['native_resources'];require(natives and any(n['phase']=='train' for n in natives),'resource_admission_missing_Train_peak')
        peaks=[]
        for n in natives:
            u=n['usage'];require(u['kind']=='timelearner_closed_cgroup_resource_usage' and u['schema_version']==2 and
                u['includes_observer'] and u['observer_kept_cgroup_alive'] and
                u['control_group']==u['collector_control_group'],'resource_admission_unbound_peak')
            events=dict(line.split() for line in u['kernel_values']['memory.events'].splitlines())
            require(events['oom']==events['oom_kill']=='0','resource_admission_OOM_is_not_a_valid_pilot')
            peak=int(u['kernel_values']['memory.peak']);require(peak>0,'resource_admission_empty_peak');peaks.append(peak)
        parent=int(p['controller_resources']['memory.peak']);require(parent>0,'resource_admission_parent_peak_missing')
        # Sum separate maxima conservatively; the Python audit's later peak
        # need not have overlapped the Native peak.
        memory=parent+max(peaks);working=p['working_disk_peak_observed_bytes']
        primary=v['expanded_bytes']+2*v['archive_bytes']+2*publication['references']['bundle/bundle.json']['bytes']
        rows.append(dict(condition_id=p['condition_id'],terminal=ref,native_peak_bytes=max(peaks),
            controller_peak_bytes=parent,conservative_combined_memory_bytes=memory,
            observed_working_bytes=working,retained_primary_storage_bytes=primary,
            scientific_convergence=p['study_converged']))
    require(observed==expected,'resource_admission_incomplete_factor_coverage')
    padded=lambda values:(max(values)*3+1)//2
    memory=padded([r['conservative_combined_memory_bytes'] for r in rows])
    working=padded([r['observed_working_bytes'] for r in rows])
    primary=padded([r['retained_primary_storage_bytes'] for r in rows])
    require(memory<=24*GIB and working<=80*GIB and primary<=112*GIB,
        'resource_admission_observed_peaks_plus_50_percent_exceed_declared_reserves')
    return dict(kind='dendr_timelearner2_eight_profile_resource_admission',schema_version=1,
        execution='completed',validity='valid',mass_series_admitted=True,pilot_terminals=references,cases=rows,
        reserve_factor=1.5,required_memory_with_reserve_bytes=memory,
        required_working_with_reserve_bytes=working,required_primary_with_reserve_bytes=primary,
        worker_demands=dict(slots=1,memory_bytes=24*GIB,disk_bytes=80*GIB),primary_disk_reservation_bytes=112*GIB,
        native_memory_ceiling_bytes=16*GIB,controller_ceiling_during_native_bytes=8*GIB,
        primary_source_ceiling_bytes=32*GIB,convergence_required_for_resource_admission=False,
        per_condition_private_numerical_preview_still_required=True,scientific_trains_launched=0,scientific_verdict=None)
