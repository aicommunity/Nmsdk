"""Full physical archive consistency, without native training/history claims.

Used for legacy and explicitly adopted service models alike. Native XML import
and real execution remain separate evidence; no fake stopped-state is created.
"""
import copy
import json
import struct

from .capacitance_evidence import _images
from .composite_source_evidence import _classes, audit_dataset_source, audit_snapshot, keys
from .model_identity import canonical_model_sha256 as digest
from .native_evidence import EvidenceError, count, number, require
from .native_model_spec import validate_model_spec
from .recognition_evidence import _physical


def _archive(value):
    keys(value, {'kind', 'schema_version', 'encoding', 'dynamic_checkpoint', 'metadata',
                 'graph', 'class_definitions', 'sha256'}, 'physical_archive_fields')
    require(value['kind'] == 'timelearner_model_archive' and type(value['schema_version']) is int
            and value['schema_version'] == 2 and value['dynamic_checkpoint'] is False
            and value['encoding'] == 'native-xml-and-model-identity-v2'
            and value['sha256'] == digest({k: v for k, v in value.items() if k != 'sha256'}),
            'physical_archive_schema_or_digest')
    nodes = audit_snapshot(value['graph'])
    images = _images(value['class_definitions'])
    require(_classes(nodes) <= set(images), 'physical_archive_storage_closure')
    return nodes, images


def audit_physical_archive_data(package):
    try:
        keys(package, set(('kind schema_version data_only dynamic_checkpoint certificate implementation_id '
            'model_revision configuration dataset neuron source_neuron source_boundary transformation sha256').split()),
            'physical_archive_data_fields')
        require(package['kind'] == 'timelearner_physical_archive_data' and type(package['schema_version']) is int
                and package['schema_version'] == 1 and package['data_only'] is True
                and package['dynamic_checkpoint'] is False and package['certificate'] is None
                and package['sha256'] == digest({k: v for k, v in package.items() if k != 'sha256'}),
                'physical_archive_data_schema_or_digest')
        source, actual = package['source_neuron'], package['neuron']
        original_nodes, original_images = _archive(source)
        nodes, images = _archive(actual)
        require(original_images == images, 'physical_archive_images_changed')
        boundary = package['source_boundary']
        keys(boundary, {'kind', 'schema_version', 'model_revision', 'archive_sha256'}, 'physical_archive_source_fields')
        require(boundary['kind'] == 'matched_closed_physical_model' and type(boundary['schema_version']) is int
                and boundary['schema_version'] == 1 and boundary['archive_sha256'] == source['sha256']
                and boundary['model_revision'] == source['graph']['identity']['sha256']
                and package['model_revision'] == actual['graph']['identity']['sha256'], 'physical_archive_source_binding')
        model = package['configuration']['model']; validate_model_spec(model)
        size = len(model['inputs']); frequency = count(model['frequency_hz'])
        require(size == len(model['initial_isi']) and size > 0 and type(model['branch']) is bool,
                'physical_archive_model_dimension')
        dataset = audit_snapshot(package['dataset'], dataset=True)
        audit_dataset_source(dataset, model, package['configuration']['stimulus_profile'], model['initial_isi'])
        require((_classes(nodes) | _classes(dataset)) <= set(images)
                and nodes['$']['class'] == original_nodes['$']['class'] == model['neuron_class']
                and all(node['frequency_hz'] == str(frequency) for node in list(nodes.values()) + list(dataset.values())),
                'physical_archive_effective_clock_or_classes')
        transformation = package['transformation']
        keys(transformation, {'routing', 'attachment_positions', 'activated_synapse_paths', 'threshold'},
             'physical_archive_transformation_fields')
        positions = transformation['attachment_positions']; activated = transformation['activated_synapse_paths']
        threshold = number(transformation['threshold'])
        require(type(positions) is list and len(positions) == size and all(count(v) >= 1 for v in positions)
                and type(activated) is list and len(set(activated)) == len(activated) and threshold >= 0,
                'physical_archive_transformation_values')
        require(transformation['routing'] == ('activate_declared_branch_banks' if model['branch'] else 'preserve_source'),
                'physical_archive_routing_scope')
        expected_paths = set()
        if model['branch']:
            for position in positions:
                path = '$.Dendrite1_'+str(count(position)); bank = original_nodes[path]
                value = bank['parameters']['NumExcitatorySynapses']['data']
                require(value['type'] == 'signed_integer', 'physical_archive_bank_size_type')
                members = int(value['value']); require(1 <= members <= 128, 'physical_archive_bank_size')
                expected_paths.update(path+'.ExcSynapse'+str(i) for i in range(1, members+1))
        require(set(activated) == expected_paths and all(path in nodes for path in activated),
                'physical_archive_activated_bank_inventory')

        metadata = actual['metadata']; expected_metadata = copy.deepcopy(source['metadata'])
        require(package['implementation_id'] == metadata['implementation_id'] == expected_metadata['implementation_id']
                and metadata['state_kind'] == expected_metadata['state_kind'] == 'diagnostic'
                and metadata['training']['certificate'] is None, 'physical_archive_no_training_certificate')
        calibration = metadata['calibration']; path = calibration['ltzone_path']
        require(path in nodes and path == expected_metadata['calibration']['ltzone_path']
                and _physical(nodes[path], 'Threshold') == threshold == number(calibration['threshold']),
                'physical_archive_threshold_readback')
        expected_metadata['calibration'].update(status='fixed', protocol='matched-real-probe-fixed-threshold', threshold=threshold)
        require(metadata == expected_metadata, 'physical_archive_metadata_claim_changed')
        expected = copy.deepcopy(source['graph']['identity']['model'])
        expected_node = next(node for node in expected['nodes'] if node['path'] == path)
        expected_node['parameters']['Threshold']['data']['value'] = struct.pack('>d', 0. if threshold == 0 else threshold).hex()
        bindings = expected['bindings']
        for activated_path in activated:
            target = activated_path+':Input'
            prior = [row for row in bindings if row['target'] == target]
            require(all(row['kind'] == 'stimulus_port' and row['source'] == 'burst' for row in prior),
                    'physical_archive_activation_replaces_internal_binding')
            bindings[:] = [row for row in bindings if row['target'] != target]
            bindings.append(dict(kind='stimulus_port', slot='0', source='burst', target=target))
        effective = copy.deepcopy(actual['graph']['identity']['model'])
        # Native identities retain deterministic traversal order. The allowed
        # edit check compares the complete binding multiset independently of
        # that order; all node order, arrays, caches and values remain exact.
        key = lambda row: json.dumps(row, sort_keys=True, ensure_ascii=False)
        expected['bindings'] = sorted(expected['bindings'], key=key)
        effective['bindings'] = sorted(effective['bindings'], key=key)
        require(expected == effective, 'physical_archive_unallowed_model_edit')
        return dict(kind='physical_archive_data_audit', schema_version=1, data_only=True,
            model_revision=package['model_revision'], pattern_size=size, branch=model['branch'],
            frequency_hz=frequency, threshold_path=path, threshold_classes=[nodes[path]['class']],
            effective_threshold=threshold, source_training_evidence_checked=False, native_import_verified=False,
            training_certificate_transferred=False, calibration_confirmed=False, evaluation_verdict=None)
    except EvidenceError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, StopIteration) as error:
        raise EvidenceError('malformed_physical_archive_data:'+str(error)) from error
