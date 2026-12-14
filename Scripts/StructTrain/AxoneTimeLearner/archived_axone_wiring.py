"""Read-only wiring/rest-state audit of the stock axon membrane archive profile.

This is deliberately not a replacement for the native model archive loader,
training evidence, dynamic traces, or an equivalence test after node deletion.
"""
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from pathlib import Path, PurePosixPath

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256

MAX_RAW = 32 * 1024**2


def need(condition, reason):
    if not condition:
        raise ValueError('archived_axon_wiring_' + reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate_json_key')
            result[key] = value
        return result

    def constant(value):
        raise ValueError('archived_axon_wiring_nonfinite_json:' + value)

    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def decode_bound(stored, ref):
    need(type(ref['raw_bytes']) is int and 0 < ref['raw_bytes'] <= MAX_RAW, 'raw_limit')
    need(len(stored) == ref['stored_bytes'] and sha(stored) == ref['stored_sha256'], 'stored_binding')
    if ref['encoding'] == 'identity':
        raw = stored
    else:
        need(ref['encoding'] == 'qt-qcompress-zlib-v1' and len(stored) > 4 and
             int.from_bytes(stored[:4], 'big') == ref['raw_bytes'], 'compression_header')
        decoder = zlib.decompressobj()
        raw = decoder.decompress(stored[4:], ref['raw_bytes'] + 1)
        need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail, 'compression_extent')
    need(len(raw) == ref['raw_bytes'] and sha(raw) == ref['raw_sha256'], 'raw_binding')
    return strict_json(raw)


def member(root, name):
    need(type(name) is str and '\\' not in name, 'relative_archive_path')
    relative = PurePosixPath(name)
    need(not relative.is_absolute() and all(p not in ('..', '.', '') for p in relative.parts), 'relative_archive_path')
    root = Path(root).resolve(strict=True)
    path = (root / name).resolve(strict=True)
    need(path.is_relative_to(root) and path.is_file(), 'archive_path_escape')
    return path


def field(node, name):
    matches = [f for section in ('Parameters', 'State') for s in node.findall(section) for f in s.findall(name)]
    need(len(matches) == 1, 'unique_xml_field:' + name)
    return matches[0]


def zero_matrix(node, name):
    value = field(node, name)
    need(value.get('Type') in ('MDMatrix<d>', 'MDMatrix<double>') and not list(value), 'matrix_type:' + name)
    rows, cols = value.get('Rows'), value.get('Cols')
    tokens = (value.text or '').split()
    need((rows, cols, len(tokens)) in (('0', '0', 0), ('1', '1', 1)), 'matrix_shape:' + name)
    need(all(math.isfinite(float(x)) and float(x) == 0 for x in tokens), 'nonzero_state:' + name)
    return rows + 'x' + cols


def scalar_zero(node, name, types):
    value = field(node, name)
    need(value.get('Type') in types and not list(value), 'scalar_type:' + name)
    text = (value.text or '').strip()
    need(text in ('0', '0.0', '0.000000', '-0', '-0.0'), 'nonzero_state:' + name)


def parameter(nodes, xml, path, name, kind):
    p = nodes[path]['parameters'][name]
    need(p['binding'] is False and p['data']['type'] == kind, 'bound_or_wrong_parameter:' + path + ':' + name)
    expected = p['data']['value']
    actual = field(xml[path], name)
    need(not list(actual), 'nested_parameter:' + name)
    text = actual.text or ''
    if kind == 'utf8':
        need(actual.get('Type') == 'std::string' and text == expected, 'xml_parameter:' + name)
    elif kind == 'signed_integer':
        need(actual.get('Type') == 'int' and text == expected, 'xml_parameter:' + name)
    else:
        raise ValueError('unsupported_audit_parameter_kind')
    return expected


def xml_graph(graph, nodes):
    text = graph['native_xml']
    need(type(text) is str and len(text.encode()) <= MAX_RAW and sha(text.encode()) == graph['native_xml_sha256'], 'native_xml_digest')
    need('<!DOCTYPE' not in text.upper() and '<!ENTITY' not in text.upper(), 'xml_declaration')
    document = ET.fromstring(text)
    need(document.tag == 'TimeLearnerNativeGraph' and len(document) == 1, 'xml_root')
    root = document[0]
    need(root.tag == graph['component_name'] and root.get('Class') == graph['component_class'], 'xml_component')
    result, edges = {}, set()

    def endpoint(owner, element):
        component = (element.text or '').strip()
        need(component in ('', '.') or (not component.startswith('$') and all(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', p) for p in component.split('.'))),
             'native_link_component')
        name = element.get('Name')
        need(bool(name), 'native_link_property')
        return owner + ('.' + component if component not in ('', '.') else '') + ':' + name

    def walk(element, path):
        need(path in nodes and path not in result and element.get('Class') == nodes[path]['class'], 'xml_node:' + path)
        result[path] = element
        for tag in ('Components', 'Parameters', 'State', 'Links'):
            need(len(element.findall(tag)) <= 1, 'duplicate_xml_section')
        components = element.find('Components')
        children = list(components) if components is not None else []
        need([c.tag for c in children] == nodes[path]['child_order'], 'xml_child_order:' + path)
        for links in element.findall('Links'):
            for link in links:
                items = link.findall('Item')
                need(len(items) == 1, 'native_link_item')
                source = endpoint(path, items[0])
                for destination in link.findall('Connector'):
                    edges.add((source, endpoint(path, destination)))
        for child in children:
            walk(child, path + '.' + child.tag)

    walk(root, '$')
    need(set(result) == set(nodes), 'xml_node_inventory')
    return result, edges


def audit_archive(archive):
    need(archive['kind'] == 'axone_network_archive' and type(archive['schema_version']) is int and archive['schema_version'] == 1,
         'archive_schema')
    need(archive['dynamic_checkpoint'] is False and archive['training_attested'] is False, 'archive_scope')
    body = {k: v for k, v in archive.items() if k != 'sha256'}
    need(canonical_model_sha256(body) == archive['sha256'], 'archive_digest')
    graph = archive['graph']
    identity = graph['identity']
    need(identity['valid'] is True and not identity['diagnostics'] and identity['kind'] == 'semantic_model_identity' and
         identity['canonical_encoding'] == 'length-framed-utf8-binary64-v1' and identity['schema_version'] == 1, 'identity_scope')
    model = identity['model']
    need(model['schema_version'] == 1 and canonical_model_sha256(model) == identity['sha256'], 'identity_digest')
    nodes = {n['path']: n for n in model['nodes']}
    need(len(nodes) == len(model['nodes']), 'duplicate_node')
    xml, native_edges = xml_graph(graph, nodes)
    bindings = model['bindings']
    tree = archive['bindings']['tree']
    need(type(tree) is str and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', tree), 'tree_binding')
    prefix = '$.' + tree
    segments = [n['path'] for n in model['nodes'] if n['class'] == 'NAxoneSegment']
    need(segments and all(s.startswith(prefix + '.') for s in segments), 'segment_scope')
    contacts, zero_shapes, classes = 0, Counter(), Counter()
    for segment in segments:
        membrane = segment + '.Soma'
        need(nodes[membrane]['class'] == 'NPMembraneBio' and nodes[membrane]['child_order'] ==
             ['ExcSynapse1', 'InhSynapse1', 'ExcChannel', 'InhChannel'], 'stock_membrane_profile')
        for count in ('NumExcitatorySynapses', 'NumInhibitorySynapses'):
            need(parameter(nodes, xml, membrane, count, 'signed_integer') == '1', 'internal_contact_count')
        expected = set()
        for polarity, upstream in (('Exc', 'Inertial'), ('Inh', 'PosGenerator')):
            synapse = membrane + '.' + polarity + 'Synapse1'
            channel = membrane + '.' + polarity + 'Channel'
            need(nodes[synapse]['class'] == 'NPSynapseBio' and not nodes[synapse]['child_order'], 'stock_synapse_profile')
            need(parameter(nodes, xml, synapse, 'TrainerClassName', 'utf8') == '', 'internal_synapse_trainer')
            for name in ('Input', 'WeightInput'):
                target = synapse + ':' + name
                need(not any(b['target'] == target for b in bindings) and not any(t == target for _, t in native_edges), 'connected_internal_input:' + target)
                zero_shapes[name + ':' + zero_matrix(xml[synapse], name)] += 1
            for name in ('Output', 'OutInCopy'):
                zero_matrix(xml[synapse], name)
            scalar_zero(xml[synapse], 'PreOutput', ('double',))
            scalar_zero(xml[synapse], 'InputPulseSignal', ('bool',))
            expected.update(((segment + '.' + upstream + ':Output', channel + ':ChannelInputs'),
                             (synapse + ':Output', channel + ':SynapticInputs'),
                             (channel + ':Output', segment + '.LTZone:Inputs')))
            classes[nodes[synapse]['class']] += 1
            contacts += 1
        expected.add((segment + '.LTZone:Output', membrane + ':InputFeedbackSignal'))
        targets = {target for _, target in expected}
        actual = [b for b in bindings if b['target'] in targets]
        need(len(actual) == len(expected) and all(b['kind'] == 'property_pointer' for b in actual) and
             {(b['source'], b['target']) for b in actual} == expected, 'direct_segment_wiring')
        need({edge for edge in native_edges if edge[1] in targets} == expected, 'native_segment_wiring')
        for node in nodes.values():
            for alias in node['aliases']:
                destination = node['path'] + ('.' + alias['component'] if alias['component'] else '')
                need(not destination.startswith(membrane + '.ExcSynapse') and not destination.startswith(membrane + '.InhSynapse'),
                     'internal_synapse_alias')
    return dict(segments=len(segments), internal_synapses=contacts, unconnected_zero_inputs=contacts,
                unconnected_zero_weight_inputs=contacts, rest_outputs_zero=contacts, internal_trainers=0,
                direct_segment_wirings=len(segments), native_xml_nodes=len(xml), native_xml_edges=len(native_edges),
                zero_matrix_shapes=dict(zero_shapes), synapse_classes=dict(classes),
                archive_sha256=archive['sha256'], model_identity_sha256=identity['sha256'])
