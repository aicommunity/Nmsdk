"""Metadata readiness never grants Test access; full locking requires owned Main."""
import sys
from . import dendr_evaluation_lock as locking
from .external_archive import resolve
from .native_evidence import load,require

GIB=1024**3


def coverage(matrix,rows):
    required=locking.required_primary_conditions(matrix)
    all_conditions={c['id']:c for c in matrix};seen=set();present=set()
    for row in rows:
        identity=row['condition_id'];frequency=row['frequency_hz']
        require(identity in all_conditions,'global_lock_readiness_foreign_condition')
        item=locking.key(identity,frequency)
        require(item not in seen,'global_lock_readiness_duplicate_frequency_model');seen.add(item)
        primary=2000 if all_conditions[identity]['receiver_capacity_f']==1e-9 else 20000
        if frequency==primary and identity in required:present.add(item)
    expected={locking.key(identity,2000 if c['receiver_capacity_f']==1e-9 else 20000)
        for identity,c in required.items()}
    return dict(kind='dendr_timelearner2_global_lock_readiness',schema_version=1,
        retained_Cal_models=len(rows),required_primary_comparison_models=160,
        present_primary_comparison_models=len(present),missing_primary_comparison_models=sorted(expected-present),
        metadata_coverage_complete=expected==present,full_scientific_source_joins_performed=False,
        global_lock_published=False,Test_authorized=False,native_model_calls=0)


def inspect(context,matrix,Cal_job_ids):
    require(0<len(Cal_job_ids)<=1280 and len(set(Cal_job_ids))==len(Cal_job_ids),
        'global_lock_readiness_unique_Cal_jobs_required')
    rows=[]
    for job in sorted(Cal_job_ids):
        sources=locking.sources_for_Cal(context,job)
        terminal=load(resolve(sources['Cal_terminal'],context))
        require(terminal['execution']=='completed' and terminal['validity']=='valid',
            'global_lock_readiness_Cal_not_closed_valid')
        cal=load(resolve(sources['Cal_result'],context))
        require(cal['Test_launched'] is False and cal['original_Train_changed'] is False and
            cal['physical_windows'] in (17,51) and cal['scientific_trains']==0,
            'global_lock_readiness_Cal_contract_changed')
        rows.append(dict(Cal_job_id=job,Cal_result=sources['Cal_result'],
            condition_id=cal['condition_id'],frequency_hz=cal['frequency_hz']))
    return dict(coverage(matrix,rows),retained_Cal_sources=rows)


def publish_guarded(context,matrix,Cal_job_ids,work,campaign,main,lease):
    """The caller's bounded Linux unit keeps this positive lease throughout.

    This is the operational entry point; missing comparison models prohibit
    every physical DATA reader and publication, regardless of Cal quality.
    Existing publish_lock revalidates every source and freezes the exact choice.
    """
    require(sys.platform=='linux','global_lock_requires_compute_executor')
    owned=main.owned_lease(lease['token'])
    require(owned['state']=='held' and owned['demands']['slots']>=1 and
        owned['demands']['memory_bytes']>=8*GIB,'global_lock_requires_positive_owned_Main_8GiB')
    readiness=inspect(context,matrix,Cal_job_ids)
    require(readiness['metadata_coverage_complete'],'global_lock_comparison_inventory_incomplete')
    main.heartbeat(lease['token'],ttl_seconds=21600)
    return locking.publish_lock(context,matrix,Cal_job_ids,work,campaign)
