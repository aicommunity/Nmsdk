"""Original queue616 only. Independent replay of metadata, never of the model."""
import json
from pathlib import Path
import p8_actual_frozen_binding as builder
import p8_frozen_evaluation_archive as archive

WORKSPACE = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen-evaluation-bindings-v1/evaluation616-span200.json'
ATTEMPT = 'p8-evaluation613-n15-span200-r01-seq-01'


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def reconstruct(raw, span):
    """50 is for qualification only. No fallback if the actual receipt is missing."""
    builder.need(type(span) is int and span in (50, 200), 'original616_only')
    definition = dict(span_ms=span, stage=616, node='AQUA3060',
                      source_root='4bf44566c4493cc559008257509cf756b4bd5b0f',
                      source_bin='83fdd809c15c807cdd1a0b4332d27e77a9f004d5')
    scope = [100, 200] if span == 50 else []
    return builder.build([definition], raw, outstanding_unstarted_spans_ms=scope)


def verify(raw, published, authority, destination, span):
    builder.need(authority['span_ms'] == span, 'consumer_duration')
    contract = archive.SelectedContract(authority)
    builder.need(builder.record(published) == contract.BINDING_RECORD, 'consumer_published_bytes')
    actual = reconstruct(raw, span)
    builder.need(encoded(actual) == published, 'consumer_startup_reconstruction')
    with Path(destination).open('xb') as stream:
        stream.write(published)
    builder.need(contract.bindings(destination) == actual, 'consumer_selected_case')
    return contract, actual


def prepare(ctx, role):
    own, policy = ctx.declaration()
    builder.need(role in ('publish', 'read') and ctx.node == policy['node'] == 'AQUA3060'
                 and policy['binding_workspace'] == WORKSPACE
                 and policy['kind'] == ('axone_P8_frozen_Evaluation_case_publisher' if role == 'publish'
                                        else 'axone_P8_full_frozen_Evaluation_reader200')
                 and all(policy[k] is False for k in ('Native_allowed', 'models_allowed',
                                                       'new_claims_allowed', 'new_tickets_allowed')),
                 'consumer_role_and_scope')
    limits = policy['limits']
    builder.need(limits['memory_bytes'] == (2 if role == 'publish' else 4) * 1024**3
                 and limits['maximum_processes'] == 16
                 and 0 < policy['maximum_wait_seconds'] < limits['maximum_wall_seconds'] <= 604800,
                 'consumer_finite_limits')
    if role == 'read':
        roots = policy['allowed_publication_roots']
        builder.need(isinstance(roots, list) and len(roots) == 1 and len(roots[0]) == 40
                     and set(roots[0]) <= set('0123456789abcdef'), 'consumer_publisher_commit')
    authority = policy['selected_frozen_binding']
    builder.need(authority == archive.selected_authority() and authority['span_ms'] == 200,
                 'consumer_colocated_200_only')
    def raw(path):
        return ctx.blob(ctx.receiver / 'Bin', own['bin_commit'], path)
    path = ctx.own / 'frozen-evaluation-bindings.json'
    contract, binding = verify(raw, raw(WORKSPACE), authority, path, 200)
    builder.need(list(binding['cases']) == [ATTEMPT], 'consumer_actual200_only')
    return contract, binding, path


def publish(ctx, support):
    from p8_cohort_case_publication import watch_cases
    contract, binding, path = prepare(ctx, 'publish')
    return watch_cases(ctx, support, binding, contract=contract, binding_filename=path.name)


def read(ctx, *, data_root, output, sealer, pool, evaluation_reader, input_bytes):
    from p8_frozen_evaluation_reading import read_published_cases
    contract, _, path = prepare(ctx, 'read')
    return read_published_cases(data_root=data_root, output=output, binding_path=path,
                                sealer=sealer, pool=pool, evaluation_reader=evaluation_reader,
                                input_bytes=input_bytes, maximum_wait_seconds=ctx.protocol['maximum_wait_seconds'],
                                archive_contract=contract)
