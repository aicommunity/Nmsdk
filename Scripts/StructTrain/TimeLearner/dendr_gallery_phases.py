"""Finite retained-phase gallery contracts; no model execution or DATA reads."""
from .native_evidence import require

COUNTS = {'characterisation':17, 'candidate':17, 'confirmation':17,
          'Test':257, 'Historical':8, 'ColdTarget':1}
GIB = 1024**3


def profile(phase,worker_host='M40'):
    require(phase in COUNTS, 'gallery_unknown_retained_phase')
    require(worker_host in ('Elder','M40','Worker4'),'gallery_unknown_executor')
    if worker_host=='Worker4':
        require(phase in ('characterisation','candidate','confirmation'),'gallery_Worker4_only_Cal_phases')
        return dict(observations=17,memory_bytes=8*GIB,worker_disk_bytes=16*GIB,
            publisher_disk_bytes=12*GIB,source_expanded_ceiling_bytes=4*GIB,
            gallery_expanded_ceiling_bytes=6*GIB,maximum_archive_bytes=GIB-16*1024**2,
            primary_disk_bytes=GIB,maximum_files=4000,maximum_wall_seconds=3600)
    # Input archive + restored source + prepared raw observations + figures.
    # Publication runs separately, retaining the source and restoring its pack.
    return dict(observations=COUNTS[phase], memory_bytes=8*GIB,
        worker_disk_bytes=40*GIB, publisher_disk_bytes=26*GIB,
        source_expanded_ceiling_bytes=8*GIB, gallery_expanded_ceiling_bytes=12*GIB,
        maximum_archive_bytes=GIB-16*1024**2, primary_disk_bytes=GIB,
        maximum_files=8000, maximum_wall_seconds=21600)


def check_phase(result, phase):
    require(phase in COUNTS and result['physical_windows']==COUNTS[phase] and
        result['full_primary_checked'] is True, 'gallery_incomplete_retained_phase')
    if phase=='ColdTarget':
        require(result['kind']=='dendr_timelearner2_single_cold_target_control' and
            result['classification'] in ('TP','FN') and result['multilabel_criterion_assessed'] is False,
            'gallery_cold_target_result_scope')
    else:
        require(result['kind']=='dendr_timelearner2_independent_evaluation' and result['phase']==phase and
            result['metrics']['validity']=='valid' and len(result['metrics']['trials'])==COUNTS[phase],
            'gallery_retained_phase_identity')


def source_is_compatible(result, phase):
    require(phase in COUNTS, 'gallery_unknown_retained_phase')
    if phase in ('characterisation','candidate','confirmation'):
        require(result['kind']=='dendr_timelearner2_Cal_result' and result['Test_launched'] is False and
            result['physical_windows'] in (17,51) and result['scientific_trains']==0 and
            (phase=='characterisation' or result['physical_windows']==51), 'gallery_phase_requires_closed_Cal')
    else:
        require(result['kind']=='dendr_timelearner2_locked_Test_result' and result['scientific_trains']==0 and
            result['new_physical_windows']==266 and result['Cal_physical_windows'] in (17,51) and
            result['total_evaluation_physical_windows']==result['Cal_physical_windows']+266 and
            result['threshold_or_variant_changed'] is False and result['original_Train_or_Cal_changed'] is False,
            'gallery_phase_requires_closed_locked_Test')
