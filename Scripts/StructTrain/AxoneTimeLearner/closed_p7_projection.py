"""Read a specifically admitted closed source projection before its derivative.

No compiler, model, parent re-training or native admission. Full parent and
current compute admission remain mandatory at their existing execution gates.
"""
import copy
import hashlib
from pathlib import PurePosixPath, PureWindowsPath
import re

C = PureWindowsPath('C:/Projects/nmsdk-axone-control')
D = PureWindowsPath('E:/Nmsdk-AxoneTimeLearner-Data')
PUBLICATION = D/'Reviews/bound-p7-author407-01/publication.json'
OWNER = C/'bound-p7-author407-owner-01/result.json'
PROOF = PUBLICATION.parent/'verification.json'
INVENTORY = PUBLICATION.parent/'projection-files.json'
PROJECTION = PureWindowsPath('C:/Projects/axp7-bind407-01')
SNAPSHOT = C/'bound-p7-author407-source-01/source'
PUBLISHER = D/'Reviews/accounted-publication375-01/publication.json'
ROOT = '9ed7994e74f0931f733c37d3fc6412c8ee77b518'
BIN = 'f8cc369fe6e333377fdde8fd492258724dc339e1'
WORKER_FT = '134412462303764100'
CLOSED434 = D/'Reviews/bound-p7-author434-02/publication.json'
CLOSED434_ROUTE = 'closed434-source02'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/'
MIB = 1024**2


def need(value, reason):
    if not value:
        raise ValueError('closed_P7_projection_'+reason)


def reference(value, path, maximum=MIB):
    need(type(value) is dict and set(value) == {'path', 'bytes', 'sha256'} and
         type(value['path']) is str and PureWindowsPath(value['path']) == path and
         type(value['bytes']) is int and 0 < value['bytes'] <= maximum and
         type(value['sha256']) is str and re.fullmatch('[0-9a-f]{64}', value['sha256']), 'physical_reference')
    return copy.deepcopy(value)


def natural(job):
    return (job.get('execution') == 'completed' and job.get('validity') == 'valid' and
            type(job.get('returncode')) is int and job['returncode'] == 0 and
            job.get('all_processes_closed') is True and job.get('descendants_terminated') is False)


def authoring_paths(publication_record):
    """Finite identities; a new marker cannot impersonate failed407 or434-01."""
    need(type(publication_record) is dict and type(publication_record.get('path')) is str,
         'source_publication_record')
    path = PureWindowsPath(publication_record['path'])
    if path == PUBLICATION:
        return dict(publication=PUBLICATION, owner=OWNER, proof=PROOF, inventory=INVENTORY,
            projection=PROJECTION, snapshot=SNAPSHOT, publisher=PUBLISHER, root=ROOT, bin=BIN,
            worker_ft=WORKER_FT, registry=C/'bound-p7-capacity407-01', successor=False)
    need(path == CLOSED434, 'registered_source_publication')
    import bound_p7_authoring as authoring
    output = CLOSED434.parent
    return dict(publication=CLOSED434, owner=C/'bound-p7-author434-owner-02/result.json',
        proof=output/'verification.json', inventory=output/'projection-files.json',
        projection=PureWindowsPath('C:/Projects/axp7-bind434-02'),
        snapshot=C/'bound-p7-author434-source-02/source', publisher=PureWindowsPath(authoring.CLOSED432),
        root='746171d0de46eba27c8c367fe99273c4753fc139',
        bin='0132b37421544ea1f650c7c05c2cb4e25d73e745', worker_ft='134412908101491643',
        worker_job='Local\\AxoneWorker-103b89a4-d6ee-4f10-a6e5-98f65fa92902',
        registry=C/'bound-p7-capacity434-02', successor=True)


def catalogue_publication(gate):
    """Canonical successor role; legacy keys are confined to the legacy route."""
    paths = authoring_paths(gate['publication'])
    if paths['successor']:
        need(gate.get('source_authoring_route') == CLOSED434_ROUTE and
             'original375_publication' not in gate and 'original407_may_not_be_repeated' not in gate,
             'explicit_successor_without_legacy_impersonation')
        return reference(gate['catalogue_publication'], paths['publisher'])
    need('source_authoring_route' not in gate and 'catalogue_publication' not in gate,
         'separate_legacy_role')
    return reference(gate['original375_publication'], PUBLISHER)


def closed_authoring(publication_record, bound):
    """Authenticate the actual fixed producer/worker and every final-marker link."""
    paths = authoring_paths(publication_record)
    marker_ref = reference(publication_record, paths['publication'])
    marker = bound(marker_ref)
    need(set(marker) == {'kind', 'complete', 'owner', 'verification', 'models_executed',
                        'compiler_executed', 'scientific_P7_admitted'} and
         marker['kind'] == 'axone_closed_full_P7_authoring_publication' and marker['complete'] is True and
         all(marker[key] is False for key in ('models_executed', 'compiler_executed', 'scientific_P7_admitted')),
         'original_closed_marker')
    owner_ref = reference(marker['owner'], paths['owner'])
    proof_ref = reference(marker['verification'], paths['proof'])
    owner = bound(owner_ref)
    need(owner.get('finished') is True and owner.get('complete') is True and
         owner.get('models_executed') is False and owner.get('scientific_P7_admitted') is False and
         owner.get('verification') == proof_ref and natural(owner['owned_job']) and
         owner['owned_job']['process_times']['creation_filetime'] == paths['worker_ft'], 'original_naturally_closed_owner')
    if paths['successor']:
        need(owner['owned_job'].get('job_name') == paths['worker_job'], 'actual434_owned_job')
    proof = bound(proof_ref)
    need(proof.get('finished') is True and proof.get('complete') is True and
         proof.get('compiled_sdk_unchanged') is True and
         all(proof.get(key) is False for key in ('compiler_executed', 'models_executed',
             'training_performed', 'scientific_P7_admitted')), 'closed_non_model_authoring')
    need(proof['producer_root'] == paths['root'] and proof['bin_commit'] == paths['bin'] and
         PureWindowsPath(proof['source_snapshot']) == paths['snapshot'] and
         PureWindowsPath(proof['projection_directory']) == paths['projection'], 'original_source_projection')
    if paths['successor']:
        need(proof.get('qualified_materializer_reused') is True and
             proof.get('qualified_dependency_delta_rechecked') is True and
             all(proof.get(key) is False for key in ('original407_repeated', 'original410_repeated',
                 'old_source_suites_repeated')), 'actual434_qualified_source_scope')
    numbers = dict(configuration_files=35601, parent_count=310, scientific_cases=16740,
                   group_count=1674, complete_numeric_parents=300, partial_numeric_parents=10, control_aliases=11)
    need(all(type(proof.get(key)) is int and proof[key] == expected for key, expected in numbers.items()) and
         proof.get('p6_full_numeric_completion') is False, 'full_scope_without_partial_promotion')
    inventory = reference(proof['projection_inventory'], paths['inventory'], 32*MIB)
    publisher = reference(proof['actual_publication'], paths['publisher'])
    need(PureWindowsPath(proof['capacity_policy']['registry_directory']) == paths['registry'],
         'original_quantity_registry')
    if paths['successor']:
        import bound_p7_authoring as authoring
        authoring.publication_paths(publisher)
        return dict(publication=marker_ref, owner=owner_ref, proof=proof_ref, inventory=inventory,
            catalogue_publication=publisher, source_authoring_route=CLOSED434_ROUTE,
            projection_directory=str(paths['projection']), source_snapshot=str(paths['snapshot']),
            records=[marker_ref, owner_ref, proof_ref, inventory], scientific_P7_admitted=False,
            source_authoring_may_not_be_repeated=True)
    return dict(publication=marker_ref, owner=owner_ref, proof=proof_ref, inventory=inventory,
                original375_publication=publisher, projection_directory=str(PROJECTION),
                source_snapshot=str(SNAPSHOT), records=[marker_ref, owner_ref, proof_ref, inventory],
                scientific_P7_admitted=False, original407_may_not_be_repeated=True)


def member(name):
    need(type(name) is str and name.startswith(BASE) and '\\' not in name and ':' not in name and
         all(part not in ('', '.', '..') for part in name.split('/')) and
         str(PurePosixPath(name)) == name and name.endswith('.json'), 'relative_configuration_member')
    return name


def read_projection(gate, inventory, load):
    """Read every declared source byte, including the last unselected condition."""
    need(inventory.get('kind') == 'axone_full_P7_authoring_projection' and
         type(inventory.get('schema_version')) is int and inventory['schema_version'] == 1 and
         all(type(inventory.get(key)) is int and inventory[key] == expected for key, expected in
             dict(configuration_files=35601, parent_count=310, scientific_cases=16740,
                  group_count=1674, control_aliases=11).items()) and
         all(inventory.get(key) is False for key in ('real_model_execution_performed', 'compiler_executed',
             'scientific_P7_admitted', 'quantity_reservations_created')), 'closed_projection_inventory')
    paths = authoring_paths(gate['publication'])
    catalogue_publication(gate)
    need(gate.get('scientific_P7_admitted') is False and
         PureWindowsPath(gate['projection_directory']) == paths['projection'], 'original_projection_gate')
    refs = inventory['files']
    need(type(refs) is dict and len(refs) == 35601, 'all35601_members')
    for name, ref in refs.items():
        member(name)
        need(type(ref) is dict and set(ref) == {'bytes', 'sha256'} and type(ref['bytes']) is int and
             0 < ref['bytes'] <= MIB and type(ref['sha256']) is str and
             re.fullmatch('[0-9a-f]{64}', ref['sha256']), 'bounded_configuration_record')
    size = sum(ref['bytes'] for ref in refs.values())
    need(type(inventory.get('source_bytes')) is int and inventory['source_bytes'] == size,
         'source_byte_inventory')
    result = {}
    for name, ref in refs.items():
        raw = load(name)
        need(type(raw) is bytes and dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == ref,
             'configuration_bytes_changed')
        result[name] = raw
    return result


def prepare(publication_record, *, bound, load_original, closed_catalogue, construct, recheck, write):
    """All original and catalogue readback precedes the first derivative write.

    construct is the already-qualified408 rebind_metadata. Its full scientific
    equivalence remains required; this function adds closed-input lifecycle.
    """
    gate = closed_authoring(publication_record, bound)
    inventory = bound(gate['inventory'])
    original = read_projection(gate, inventory, load_original)
    boundary = closed_catalogue(catalogue_publication(gate))
    files, extra, summary = construct(original, boundary)
    need(summary['original_files'] == 35601 and summary['technical_members'] == 1743 and
         summary['unchanged_scientific_files'] == 33858 and summary['scientific_conditions_unchanged'] == 16740 and
         summary['parent_bindings_unchanged'] == 310 and summary['partial_numeric_parents'] == 10 and
         summary['p6_full_numeric_completion'] is False and summary['model_executed'] is False and
         summary['compiler_executed'] is False and summary['scientific_P7_admitted'] is False,
         'qualified408_scientific_equivalence')
    recheck(gate, inventory, boundary)
    output = write(files, extra, summary)
    recheck(gate, inventory, boundary)
    return dict(gate=gate, boundary=boundary, original_inventory=inventory,
                derivative_summary=summary, output=output, scientific_P7_admitted=False)
