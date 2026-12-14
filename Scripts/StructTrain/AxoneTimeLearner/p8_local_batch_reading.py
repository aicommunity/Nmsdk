"""Independently audit local private-delay proposals and actual next images.

Caller supplies increments already checked against measured feedback/arrival
edges, and integer ticks/revisions from full typed before/after model images.
No simulation, search replay, bank edits or threshold adjustment.
"""
import math
import re


def need(condition,reason):
    if not condition:raise ValueError('p8_local_batch_'+reason)


def vector(value,*,integer=False):
    need(type(value) is list and len(value)==4 and all((type(v) is int if integer else type(v) in (float,int)) for v in value) and
        all(math.isfinite(v) for v in value),'finite_four_vector')


def near_vector(actual,expected,reason):
    vector(actual);need(all(math.isclose(a,b,rel_tol=3e-11,abs_tol=2e-13) for a,b in zip(actual,expected)),reason)


def audit_batch(edit,*,increments_s,before_ticks,after_ticks,latent_ticks,epoch,before_revision,after_revision,
                plasticity_enabled,learning_presentation):
    vector(increments_s);vector(before_ticks,integer=True);vector(after_ticks,integer=True);vector(latent_ticks)
    need(type(edit) is dict and set(edit)=={'learning_presentation','plasticity_enabled','before_epoch','before_revision',
        'before_latent_ticks','increments_s','before_ticks','proposed_ticks','after_ticks','proposed_latent_ticks','latent_ticks',
        'clipped_paths','changed','resulting_epoch','resulting_revision'} and
        all(type(edit[k]) is int for k in ('learning_presentation','before_epoch','resulting_epoch')) and
        type(edit['clipped_paths']) is list and all(type(v) is int for v in edit['clipped_paths']),'typed_actual_batch_journal')
    for key in ('before_ticks','proposed_ticks','after_ticks'):vector(edit[key],integer=True)
    need(type(epoch) is int and epoch>=0 and type(learning_presentation) is int and 1<=learning_presentation<=120 and
        type(plasticity_enabled) is bool and all(1<=v<=12000 for v in before_ticks+after_ticks+latent_ticks) and
        all(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) for v in (before_revision,after_revision)),'declared_private_batch_context')
    proposed=list(latent_ticks);candidate=list(before_ticks);clipped=[]
    for i in range(3):
        unbounded=latent_ticks[i]+increments_s[i]*20000;proposed[i]=min(12000.,max(1.,unbounded))
        if unbounded!=proposed[i]:clipped.append(i)
        candidate[i]=math.floor(proposed[i]+.5)
    changed=plasticity_enabled and candidate!=before_ticks
    actual=candidate if changed else before_ticks;retained=proposed if plasticity_enabled else latent_ticks
    need(type(edit) is dict and edit['learning_presentation']==learning_presentation and
        edit['plasticity_enabled'] is plasticity_enabled and edit['before_epoch']==epoch and
        edit['before_revision']==before_revision and edit['before_ticks']==before_ticks and
        edit['proposed_ticks']==candidate and edit['clipped_paths']==clipped and edit['changed'] is changed,
        'proposal_from_measured_increment_and_retained_fraction')
    near_vector(edit['increments_s'],increments_s,'every_measured_increment')
    near_vector(edit['before_latent_ticks'],latent_ticks,'retained_fraction_before')
    near_vector(edit['proposed_latent_ticks'],proposed,'clipped_fractional_proposal')
    near_vector(edit['latent_ticks'],retained,'enabled_or_frozen_fractional_state_after')
    need(edit['after_ticks']==after_ticks==actual and edit['resulting_epoch']==epoch+int(changed) and
        edit['resulting_revision']==after_revision and (before_revision!=after_revision) is changed and
        after_ticks[3]==before_ticks[3] and retained[3]==latent_ticks[3],'actual_next_physics_revision_epoch_and_fixed_reference')
    return dict(complete=True,latent_ticks=list(retained),after_ticks=list(after_ticks),epoch=epoch+int(changed),
        changed=changed,plasticity_enabled=plasticity_enabled,learning_presentation=learning_presentation,
        clipped_paths=clipped,only_first_three_private_delays_may_change=True,fixed_reference_delay_unchanged=True,
        feedback_inputs_attested_by_this_function=False,typed_images_attested_by_this_function=False,
        models_executed=False,whole_local_training_semantics_accepted=False,full_P8_accepted=False)
