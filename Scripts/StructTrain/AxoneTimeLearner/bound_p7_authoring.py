"""Join the genuinely closed375 catalogue to complete P7 resource authoring.

This never starts models, selects a threshold or grants Native admission.
Catalogue metadata cannot replace resolve_parent's full archive readback.
"""
import copy
import hashlib
import json
from pathlib import Path

import accounted_parent_catalog as catalogue
import accounted_parent_publication as publication
import bind_robustness_batches as bindings

C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(bindings.DATA)
PUBLICATION = D/'Reviews/accounted-publication375-01/publication.json'
OWNER = C/'accounted-publication375-owner-01/result.json'
PROOF = PUBLICATION.parent/'verification.json'
REFERENCE = PUBLICATION.parent/'reference.json'
REQUEST_KIND = 'axone_robustness_parent_binding_request'


def need(value, reason):
    if not value:
        raise ValueError('bound_P7_authoring_'+reason)


def record(path):
    path = Path(path)
    digest = hashlib.sha256()
    size = 0
    with path.open('rb') as stream:
        for raw in iter(lambda: stream.read(1024**2), b''):
            size += len(raw)
            digest.update(raw)
    return dict(bytes=size, sha256=digest.hexdigest())


def read_reference(ref, maximum=1024**2):
    need(type(ref) is dict and set(ref) == {'path', 'bytes', 'sha256'}, 'physical_record')
    path = Path(ref['path'])
    need(type(ref['bytes']) is int and 0 < ref['bytes'] <= maximum and
         path.is_file() and not path.is_symlink() and not path.is_junction() and
         path.stat().st_size == ref['bytes'], 'bounded_regular_file')
    raw = path.read_bytes()
    need(dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) ==
         {key: ref[key] for key in ('bytes', 'sha256')}, 'physical_bytes')
    return json.loads(raw)


def request_from_catalogue(value, reference, publication_record):
    """Pure construction; supplied rows are still untrusted without open_catalogue."""
    catalogue.inventory(value)
    catalogue.reference_contract(reference)
    need(value['reader_producer_root'] == reference['reader_producer_root'], 'catalogue_producer')
    need(type(publication_record) is dict and set(publication_record) == {'path', 'bytes', 'sha256'} and
         Path(publication_record['path']) == PUBLICATION, 'original375_publication_path')
    publication.file_record({key: publication_record[key] for key in ('bytes', 'sha256')})
    parents = []
    for row in value['parents']:
        item = dict(model_id=row['model_id'])
        kind = row['evidence_kind']
        if kind == 'retained_composite':
            item.update(evidence_kind='retained_main_composite', completed_main_catalog=copy.deepcopy(reference))
        elif kind == 'retained_postcal_partial':
            item.update(evidence_kind=kind, retained_postcal_state=copy.deepcopy(
                row['parent_binding']['retained_postcal_parent_evidence']['state']))
        else:
            binding = row['parent_binding']
            item.update({key: binding[key]['archive_relative'] for key in
                         ('evaluation_native_pointer', 'evaluation_analysis_pointer')})
        parents.append(item)
    return dict(kind=REQUEST_KIND, schema_version=1, scope=bindings.FULL, parents=parents,
                accounted_parent_catalog=copy.deepcopy(reference),
                accounted_publication_record=copy.deepcopy(publication_record))


def publication_documents(ref):
    """Authenticate the final marker, its closed owner and exact constituent files."""
    need(type(ref) is dict and Path(ref.get('path', '')) == PUBLICATION, 'original375_publication_path')
    marker = read_reference(ref)
    need(marker.get('owner_path') == str(OWNER) and marker.get('worker_verification_path') == str(PROOF) and
         marker.get('reference_path') == str(REFERENCE), 'original375_document_paths')
    refs = [dict(path=str(path), **marker[key]) for path, key in
            ((OWNER, 'owner_record'), (PROOF, 'worker_verification'), (REFERENCE, 'reference_record'))]
    owner, proof, reference = [read_reference(row) for row in refs]
    need(owner.get('capacity_settlement') == marker.get('capacity_settlement'), 'owner_settlement')
    expected = publication.publication(reference, {key: refs[2][key] for key in ('bytes', 'sha256')}, owner,
        {key: refs[0][key] for key in ('bytes', 'sha256')}, proof,
        {key: refs[1][key] for key in ('bytes', 'sha256')}, owner['capacity_settlement'])
    expected.update(owner_path=str(OWNER), worker_verification_path=str(PROOF), reference_path=str(REFERENCE),
                    archive_pointer_path=proof['archive_pointer']['path'])
    need(marker == expected, 'exact_closed_publication')
    need(Path(marker['archive_pointer_path']) == D/reference['pointer']['archive_relative'], 'same_catalogue_pointer')
    pointer_ref = dict(path=marker['archive_pointer_path'],
                       **{key: reference['pointer'][key] for key in ('bytes', 'sha256')})
    read_reference(pointer_ref)
    return dict(reference=reference, records=[copy.deepcopy(ref), *refs, pointer_ref])


def open_catalogue(ref, data, seal):
    documents = publication_documents(ref)
    reference = documents['reference']
    from retained_p7_parent import input_adapter
    handoff = catalogue.handoff(data, reference, seal, input_adapter())
    need(handoff.get('global_parent_catalog_admitted') is True and
         handoff.get('selected_parent_still_requires_full_archive_verification') is True and
         handoff.get('p6_full_numeric_completion') is False, 'full_handoff_without_promotion')
    proof = catalogue.archive_pointer(data, reference['pointer'], seal, 'analysis', full=False)
    path = catalogue.legacy.member(data, proof['attempt_relative'])/'result.json'
    row = dict(path=str(path), **record(path))
    value = read_reference(row, 64*1024**2)
    expected_request = request_from_catalogue(value, reference, ref)
    # Retain exact closed controls and finalizers for the last pre-write check.
    records = documents['records']+[row]+list(handoff['control_records'].values())+handoff['finalizer_records']
    return dict(catalogue=value, reference=reference, request=expected_request, records=records)


def same_bindings(gate, actual):
    expected = gate['catalogue']['parents']
    by_id = {row['model_id']: row for row in actual}
    need(len(actual) == len(by_id) == 310 and set(by_id) == set(bindings.expected_parents()), 'all310_resolved_once')
    for row in expected:
        binding = by_id[row['model_id']]
        if row['evidence_kind'] == 'retained_composite':
            import retained_p7_parent as retained
            retained.shape(binding)
            evidence = binding['retained_parent_evidence']
            need(evidence['completed_main_catalog'] == gate['reference'] and
                 evidence['pointers'] == {key: row['retained_outcome']['references'][key] for key in retained.REFS} and
                 binding['model_id'] == row['model_id'] and binding['classifier_accepted_before_test'] is False,
                 'same_retained_composite')
        else:
            need(binding == row['parent_binding'], 'same_full_direct_or_partial_binding')


def bind_request(data, request, inputs, seal, codec, reader):
    """Resource CLI join: global closed admission MUST precede any selected reader."""
    reference = request.get('accounted_parent_catalog')
    physical = request.get('accounted_publication_record')
    need((reference is None) == (physical is None), 'reference_and_closed_publication_required_together')
    gate = None
    if reference is not None:
        need(request.get('scope') == bindings.FULL, 'accounted_full_scope')
        gate = open_catalogue(physical, data, seal)
        need(request == gate['request'], 'exact_complete_typed_request')
    actual = [bindings.resolve_parent(data, item, inputs, seal, codec, reader) for item in request['parents']]
    if gate is not None:
        same_bindings(gate, actual)
    files = bindings.declaration_files(actual, inputs, request['scope'], reference)
    return actual, files, gate


def unchanged(gate):
    if gate is not None:
        for ref in gate['records']:
            need(record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')},
                 'closed_evidence_changed_before_write')
