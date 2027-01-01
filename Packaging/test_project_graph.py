"""Regression cases for native saves, including legacy names and numeric channel tags."""
import unittest
from xml.etree import ElementTree as ET

import project_graph as graph
from compare_saved import topology


class ProjectDocuments(unittest.TestCase):
    def config(self, scale='0.3', field='double', links=None):
        def transfer(index):
            return (f'<elem><Item Name="Output" Index="-1">A</Item>'
                    f'<Connector Name="Inputs" Index="{index}">B</Connector></elem>')

        values = [0, 0, 1] if links is None else links
        model = ('<Model Class="Model"><Components><A Class="Source"><Parameters>'
                 f'<Scale Type="{field}">{scale}</Scale></Parameters></A><B Class="Target"/>'
                 f'</Components><Links Size="{len(values)}">{"".join(map(transfer, values))}</Links></Model>')
        config = ('<Project><MultiGeneral><NumEngines>1</NumEngines></MultiGeneral>'
                  '<Channels><00><GlobalTimeStep>2000</GlobalTimeStep>'
                  '<ModelFileName>M.xml</ModelFileName><ParametersFileName>P.xml</ParametersFileName>'
                  '</00></Channels></Project>')
        return {'project.ini': config.encode(), 'M.xml': f'<Save>{model}</Save>'.encode(),
                'P.xml': f'<SaveProperties>{model}</SaveProperties>'.encode()}

    def read(self, **args):
        return graph.read(self.config(**args), 'project.ini')

    def test_numeric_fields(self):
        ordinary = self.read()
        for edition in (self.read(scale='0,3', field='d'), self.read(scale='0.29999999999999999')):
            self.assertEqual(graph.evidence(ordinary), graph.evidence(edition))
        self.assertNotEqual(self.read(field='std::string'), ordinary)
        for text in ('inf', 'NaN', '0,1,2'):
            with self.subTest(text), self.assertRaises(ValueError):
                self.read(scale=text)
        shape = '<x Type="MDMatrix&lt;d&gt;" Rows="{}" Cols="{}">1 2</x>'
        self.assertNotEqual(*(graph.value(ET.fromstring(shape.format(*dims))) for dims in [(1, 2), (2, 1)]))

    def test_multiplicity_and_order(self):
        before = self.read()
        for indices in ([0, 1], [0, 1, 1]):
            delta = graph.compare(before, self.read(links=indices))
            self.assertEqual(len(delta['links']['removed']), 1)
        reordered = graph.compare(before, self.read(links=[1, 0, 0]))
        self.assertFalse(reordered['linkOrderEqual'])
        self.assertEqual(reordered['links'], dict(added=[], removed=[]))

    def test_not_just_top_level_counts(self):
        files = self.config()
        files['M.xml'] = files['M.xml'].replace(b'Class="Source"', b'Class="Other"')
        files['P.xml'] = files['P.xml'].replace(b'0.3', b'0.4')
        changed = graph.read(files, 'project.ini')
        summary = graph.evidence(changed)
        self.assertFalse(summary['sameNodes'] or summary['sameValues'])
        delta = graph.compare(self.read(), changed)
        self.assertEqual(delta['nodes']['changed'], ['Model.A'])
        self.assertEqual(delta['parameters']['changed'], ['Model.A/Scale'])

    def test_classification_retains_removals(self):
        before = self.read()
        cases = {}
        for label, args in [('order', [1, 0, 0]), ('loss', [0, 1]), ('new', [0, 0, 1, 2])]:
            cases[label] = {'observed': graph.compare(before, self.read(links=args))}
        result = topology(cases, 'observed')
        self.assertEqual(result['counts'], dict(unchanged=1, additionsOnly=1, removalsOrReplacements=1))
        self.assertEqual(list(result['exceptions']), ['loss'])
        self.assertEqual(result['exceptions']['loss']['removed'], 1)

    def test_bad_path_or_tree(self):
        for name, old, bad in [('project.ini', b'M.xml', b'../M.xml'), ('project.ini', b'M.xml', b'm.xml'),
                               ('M.xml', b'Size="3"', b'Size="2"'), ('M.xml', b'<B Class', b'<A Class')]:
            files = self.config()
            files[name] = files[name].replace(old, bad)
            with self.subTest(bad), self.assertRaises(ValueError):
                graph.read(files, 'project.ini')

    def test_distinguish_small_differences(self):
        a, b = self.read(scale='0.3'), self.read(scale='0.30000000000001')
        changed = graph.compare(a, b)['parameters']['changed']
        numeric = graph.numeric_changes(a['parameters'], b['parameters'], changed)
        self.assertEqual((numeric['numbers'], numeric['other']), (1, []))
        self.assertGreater(numeric['maxRelative'], 0)
        self.assertLess(numeric['maxRelative'], 1e-12)


if __name__ == '__main__':
    unittest.main()
