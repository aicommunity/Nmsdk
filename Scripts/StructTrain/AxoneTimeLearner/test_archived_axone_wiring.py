"""Faults that must prevent an unsupported disconnected-zero wiring verdict."""
import copy
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import archived_axone_wiring as a


def fixture():
    paths = [('$', 'NModel', ['Axon']), ('$.Axon', 'NAxoneTreeChain', ['Stem']),
             ('$.Axon.Stem', 'NAxoneSegment', ['Inertial', 'PosGenerator', 'Soma', 'LTZone']),
             ('$.Axon.Stem.Inertial', 'NAperiodicLink', []), ('$.Axon.Stem.PosGenerator', 'NPNeuronPosCGenerator', []),
             ('$.Axon.Stem.Soma', 'NPMembraneBio', ['ExcSynapse1', 'InhSynapse1', 'ExcChannel', 'InhChannel']),
             ('$.Axon.Stem.Soma.ExcSynapse1', 'NPSynapseBio', []), ('$.Axon.Stem.Soma.InhSynapse1', 'NPSynapseBio', []),
             ('$.Axon.Stem.Soma.ExcChannel', 'NPExcChannel', []), ('$.Axon.Stem.Soma.InhChannel', 'NPInhChannel', []),
             ('$.Axon.Stem.LTZone', 'NPulseLTZoneThreshold', [])]
    nodes, elements = {}, {}
    for path, kind, children in paths:
        nodes[path] = dict(path=path, **{'class': kind}, child_order=children, parameters={}, aliases=[])
        element = ET.Element('Model' if path == '$' else path.rsplit('.', 1)[1], Class=kind)
        ET.SubElement(element, 'Parameters')
        ET.SubElement(element, 'State')
        ET.SubElement(element, 'Components')
        elements[path] = element
        if path != '$':
            elements[path.rsplit('.', 1)[0]].find('Components').append(element)
    for name in ('NumExcitatorySynapses', 'NumInhibitorySynapses'):
        nodes['$.Axon.Stem.Soma']['parameters'][name] = dict(binding=False, data=dict(type='signed_integer', value='1'))
        ET.SubElement(elements['$.Axon.Stem.Soma'].find('Parameters'), name, Type='int').text = '1'
    for polarity in ('Exc', 'Inh'):
        path = '$.Axon.Stem.Soma.' + polarity + 'Synapse1'
        nodes[path]['parameters']['TrainerClassName'] = dict(binding=False, data=dict(type='utf8', value=''))
        ET.SubElement(elements[path].find('Parameters'), 'TrainerClassName', Type='std::string')
        state = elements[path].find('State')
        for name in ('Input', 'WeightInput', 'Output', 'OutInCopy'):
            ET.SubElement(state, name, Type='MDMatrix<double>', Rows='1', Cols='1').text = '0'
        ET.SubElement(state, 'PreOutput', Type='double').text = '0'
        ET.SubElement(state, 'InputPulseSignal', Type='bool').text = '0'
    edges = []
    for polarity, upstream in (('Exc', 'Inertial'), ('Inh', 'PosGenerator')):
        channel = '$.Axon.Stem.Soma.' + polarity + 'Channel'
        edges += [('$.Axon.Stem.' + upstream + ':Output', channel + ':ChannelInputs'),
                  ('$.Axon.Stem.Soma.' + polarity + 'Synapse1:Output', channel + ':SynapticInputs'),
                  (channel + ':Output', '$.Axon.Stem.LTZone:Inputs')]
    edges += [('$.Axon.Stem.LTZone:Output', '$.Axon.Stem.Soma:InputFeedbackSignal')]
    bindings = [dict(kind='property_pointer', source=s, target=t, slot=str(i)) for i, (s, t) in enumerate(edges)]
    links = ET.SubElement(elements['$'], 'Links')
    for source, target in edges:
        link = ET.SubElement(links, 'elem')
        for tag, endpoint in (('Item', source), ('Connector', target)):
            path, name = endpoint.rsplit(':', 1)
            ET.SubElement(link, tag, Name=name).text = path[2:]
    document = ET.Element('TimeLearnerNativeGraph')
    document.append(elements['$'])
    model = dict(schema_version=1, nodes=list(nodes.values()), bindings=bindings, caches=[])
    graph = dict(component_name='Model', component_class='NModel', native_xml=ET.tostring(document, encoding='unicode'),
                 identity=dict(valid=True, diagnostics=[], kind='semantic_model_identity', schema_version=1,
                               canonical_encoding='length-framed-utf8-binary64-v1', model=model))
    return resign(dict(kind='axone_network_archive', schema_version=1, training_attested=False, dynamic_checkpoint=False,
                       bindings=dict(tree='Axon'), graph=graph))


def resign(value):
    value['graph']['native_xml_sha256'] = a.sha(value['graph']['native_xml'].encode())
    value['graph']['identity']['sha256'] = a.canonical_model_sha256(value['graph']['identity']['model'])
    value['sha256'] = a.canonical_model_sha256({k: v for k, v in value.items() if k != 'sha256'})
    return value


class WiringFaults(unittest.TestCase):
    def setUp(self):
        self.value = fixture()

    def rejected(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            a.audit_archive(resign(self.value))

    def xml_edit(self, fn):
        root = ET.fromstring(self.value['graph']['native_xml'])
        synapse = next(e for e in root.iter() if e.tag == 'ExcSynapse1')
        fn(root, synapse)
        self.value['graph']['native_xml'] = ET.tostring(root, encoding='unicode')

    def test_stock_disconnected_zero_profile(self):
        result = a.audit_archive(self.value)
        self.assertEqual((result['segments'], result['internal_synapses'], result['internal_trainers']), (1, 2, 0))

    def test_nonzero_input_even_without_binding(self):
        self.xml_edit(lambda root, synapse: setattr(synapse.find('State/Input'), 'text', '1'))
        self.rejected('nonzero_state:Input')

    def test_nonzero_rest_output_is_not_silently_ignored(self):
        self.xml_edit(lambda root, synapse: setattr(synapse.find('State/Output'), 'text', '0.01'))
        self.rejected('nonzero_state:Output')

    def test_connected_input_even_with_zero_buffer(self):
        self.value['graph']['identity']['model']['bindings'].append(dict(kind='property_pointer', source='$.Axon:Output',
                                                                      target='$.Axon.Stem.Soma.ExcSynapse1:Input'))
        self.rejected('connected_internal_input')

    def test_connected_weight_input(self):
        self.value['graph']['identity']['model']['bindings'].append(dict(kind='external_data_source', source='outside',
                                                                      target='$.Axon.Stem.Soma.ExcSynapse1:WeightInput'))
        self.rejected('connected_internal_input')

    def test_native_only_binding(self):
        def mutate(root, synapse):
            link = ET.SubElement(root[0].find('Links'), 'elem')
            ET.SubElement(link, 'Item', Name='Output').text = 'Axon'
            ET.SubElement(link, 'Connector', Name='Input').text = 'Axon.Stem.Soma.ExcSynapse1'
        self.xml_edit(mutate)
        self.rejected('connected_internal_input')

    def test_missing_native_direct_edge(self):
        self.xml_edit(lambda root, synapse: root[0].find('Links').remove(root[0].find('Links')[0]))
        self.rejected('native_segment_wiring')

    def test_root_alias_into_synapse(self):
        self.value['graph']['identity']['model']['nodes'][0]['aliases'].append(dict(component='Axon.Stem.Soma.ExcSynapse1', property='Input'))
        self.rejected('internal_synapse_alias')

    def test_internal_trainer(self):
        self.value['graph']['identity']['model']['nodes'][6]['parameters']['TrainerClassName']['data']['value'] = 'Trainer'
        self.xml_edit(lambda root, synapse: setattr(synapse.find('Parameters/TrainerClassName'), 'text', 'Trainer'))
        self.rejected('internal_synapse_trainer')

    def test_inconsistent_xml_contact_count(self):
        self.xml_edit(lambda root, synapse: setattr(next(root.iter('NumExcitatorySynapses')), 'text', '2'))
        self.rejected('xml_parameter:NumExcitatorySynapses')

    def test_duplicate_node_even_with_resigned_identity(self):
        self.value['graph']['identity']['model']['nodes'].append(copy.deepcopy(self.value['graph']['identity']['model']['nodes'][0]))
        self.rejected('duplicate_node')

    def test_unknown_profile_is_not_assumed_neutral(self):
        self.value['graph']['identity']['model']['nodes'][6]['class'] = 'CustomSynapse'
        self.xml_edit(lambda root, synapse: synapse.set('Class', 'CustomSynapse'))
        self.rejected('stock_synapse_profile')

    def test_duplicate_input_field(self):
        self.xml_edit(lambda root, synapse: synapse.find('State').append(copy.deepcopy(synapse.find('State/Input'))))
        self.rejected('unique_xml_field:Input')

    def test_entities_are_rejected(self):
        self.value['graph']['native_xml'] = '<!DOCTYPE x [<!ENTITY x "0">]>' + self.value['graph']['native_xml']
        self.rejected('xml_declaration')

    def test_archive_digest(self):
        self.value['bindings']['tree'] = 'Other'
        with self.assertRaisesRegex(ValueError, 'archive_digest'):
            a.audit_archive(self.value)

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError, 'duplicate_json_key'):
            a.strict_json(b'{"kind":1,"kind":2}')

    def test_compressed_trailer(self):
        raw = json.dumps(self.value).encode()
        stored = len(raw).to_bytes(4, 'big') + zlib.compress(raw) + b'extra'
        ref = dict(encoding='qt-qcompress-zlib-v1', stored_bytes=len(stored), stored_sha256=a.sha(stored), raw_bytes=len(raw), raw_sha256=a.sha(raw))
        with self.assertRaisesRegex(ValueError, 'compression_extent'):
            a.decode_bound(stored, ref)

    def test_raw_decompression_limit(self):
        with self.assertRaisesRegex(ValueError, 'raw_limit'):
            a.decode_bound(b'', dict(raw_bytes=a.MAX_RAW + 1))

    def test_real_file_cannot_escape_archive_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'data'
            root.mkdir()
            (Path(directory) / 'outside').write_text('0')
            with self.assertRaisesRegex(ValueError, 'relative_archive_path'):
                a.member(root, '../outside')


if __name__ == '__main__':
    unittest.main()
