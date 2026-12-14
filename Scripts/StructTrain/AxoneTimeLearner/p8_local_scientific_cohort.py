"""Prespecified local P8 extension, sharing the retained managed targets.

This authors56 input cases, not a smaller replacement for the full P8 program.
It neither grants execution nor changes the qualified private case builder.
"""
import p8_private_scientific_case as case
import p8_common_input_panels as panels
import p8_training_input_bindings as training

FACTORS=tuple((span,1,panels.POLICIES[0],7,initial,method,case.SCHEDULES[0])
    for span in panels.SPANS for initial in training.INITIALS for method in training.METHODS[1:]) + tuple(
    (25,2,panels.POLICIES[1],0,initial,method,schedule)
    for initial in training.INITIALS for method in training.METHODS[1:] for schedule in case.SCHEDULES)


def input_paths():
    return sorted({name for factors in FACTORS for name in case.input_paths(*factors[:6]).values()})


def build(loader,*,input_bin_commit):
    values=[case.from_loader(loader,f,input_bin_commit=input_bin_commit) for f in FACTORS]
    if len(values)!=56 or len({v['id'] for v in values})!=56 or len({v['planned_physical_execution_sha256'] for v in values})!=56:
        raise ValueError('p8_local_cohort_unique_fifty_six_sources')
    return values
