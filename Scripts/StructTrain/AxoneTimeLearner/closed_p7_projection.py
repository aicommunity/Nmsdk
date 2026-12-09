"""Read the original closed407 source projection before the technical408 derivative.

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


def closed_authoring(publication_record, bound):
    """Authenticate fixed original producer/worker and every final-marker link."""
    marker_ref = reference(publication_record, PUBLICATION)
    marker = bound(marker_ref)
    need(set(marker) == {'kind', 'complete', 'owner', 'verification', 'models_executed',
                        'compiler_executed', 'scientific_P7_admitted'} and
         marker['kind'] == 'axone_closed_full_P7_authoring_publication' and marker['complete'] is True and
         all(marker[key] is False for key in ('models_executed', 'compiler_executed', 'scientific_P7_admitted')),
         'original_closed_marker')
    owner_ref = reference(marker['owner'], OWNER)
    proof_ref = reference(marker['verification'], PROOF)
    owner = bound(owner_ref)
    need(owner.get('finished') is True and owner.get('complete') is True and
         owner.get('models_executed') is False and owner.get('scientific_P7_admitted') is False and
         owner.get('verification') == proof_ref and natural(owner['owned_job']) and
         owner['owned_job']['process_times']['creation_filetime'] == WORKER_FT, 'original_naturally_closed_owner')
    proof = bound(proof_ref)
    need(proof.get('finished') is True and proof.get('complete') is True and
         proof.get('compiled_sdk_unchanged') is True and
         all(proof.get(key) is False for key in ('compiler_executed', 'models_executed',
             'training_performed', 'scientific_P7_admitted')), 'closed_non_model_authoring')
    need(proof['producer_root'] == ROOT and proof['bin_commit'] == BIN and
         PureWindowsPath(proof['source_snapshot']) == SNAPSHOT and
         PureWindowsPath(proof['projection_directory']) == PROJECTION, 'original_source_projection')
    numbers = dict(configuration_files=35601, parent_count=310, scientific_cases=16740,
                   group_count=1674, complete_numeric_parents=300, partial_numeric_parents=10, control_aliases=11)
    need(all(type(proof.get(key)) is int and proof[key] == expected for key, expected in numbers.items()) and
         proof.get('p6_full_numeric_completion') is False, 'full_scope_without_partial_promotion')
    inventory = reference(proof['projection_inventory'], INVENTORY, 32*MIB)
    publisher = reference(proof['actual_publication'], PUBLISHER)
    need(PureWindowsPath(proof['capacity_policy']['registry_directory']) == C/'bound-p7-capacity407-01',
         'original_quantity_registry')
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
    need(gate.get('scientific_P7_admitted') is False and
         PureWindowsPath(gate['projection_directory']) == PROJECTION, 'original_projection_gate')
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
    boundary = closed_catalogue(gate['original375_publication'])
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
