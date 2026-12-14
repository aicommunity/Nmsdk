"""Audit the recorded settings without requiring a console or a live project."""
import csv
import gzip
import hashlib
import json
import unittest
from xml.etree import ElementTree as ET
from article_prototypes import names, root, generate


class ArticleOverrides(unittest.TestCase):
    def test_series(self):
        path = root/'Reference-Neuron'
        with (path/'Overrides.csv').open(encoding='utf-8-sig',newline='') as f:
            report = list(csv.DictReader(f))
        raw = json.loads(gzip.decompress((path/'Overrides.json.gz').read_bytes()))
        projects = json.loads(gzip.decompress((path/'Override-XML.json.gz').read_bytes()))
        self.assertEqual(len(projects),188*8)
        presets = list(generate())
        fields = {r[0] for r in presets}
        self.assertEqual(len(fields),46)
        cases = {(r['prototype'],r['property']):r for r in report}
        self.assertEqual(len(report),184)
        self.assertEqual(set(cases),{(name,k) for name in names for k in fields})
        self.assertEqual(len({r['console_sha256'] for r in report}),1)
        self.assertEqual(len(raw),188)
        steps = ['opened']+[prefix+s for prefix in ('','cycle1_','cycle2_','cycle3_')
                          for s in ('ModelXML','Parameters','Build','Reset','FirstStep')]
        for i,name in enumerate(names):
            for prop in fields|{'factory'}:
                source = raw[name+'/'+prop]
                row = cases.get((name,prop))
                if row:
                    self.assertEqual(hashlib.sha256(source.encode('cp1251')).hexdigest(),row['trace_sha256'])
                    self.assertEqual(row['unchanged_neighbors'],'45')
                    self.assertNotEqual(row['baseline'],row['requested'])
                values = {}
                for line in csv.DictReader(source.splitlines(),delimiter='\t'):
                    key = (line['stage'],line['component'],line['property'])
                    self.assertNotIn(key,values)
                    values[key] = line['value']
                self.assertEqual(set(k[0] for k in values),set(steps))
                if row:
                    self.assertEqual(values['Parameters',name,'ready'],'0')
                for file in ['Model_00.xml','Parameters_00.xml']+[
                        prefix+f for prefix in ('','cycle1_','cycle2_') for f in ('saved.xml','parameters.xml')]:
                    doc = ET.fromstring(projects[name+'/'+prop+'/'+file])
                    cell = doc.find('Model/Components/Cell/Parameters')
                    stage = 'ModelXML' if file=='Model_00.xml' else 'Parameters'
                    for field in fields:
                        node = cell.find(field)
                        self.assertIsNotNone(node)
                        expected = values[stage,name,field]
                        actual = (node.text or '').strip()
                        if field in ('MaskInhibitionCoefficients','SynapseSites'):
                            self.assertEqual(int(node.get('Size')),len(expected.split()))
                        if actual!=expected:
                            self.assertEqual(float(actual),float(expected),(name,prop,file,field))
                for stage in steps:
                    if stage.endswith(('Reset','FirstStep')):
                        self.assertEqual(values[stage,name,'ready'],'1')
                    self.assertEqual(float(values[stage,'Model','time_s']),
                                     0.0005 if stage.endswith('FirstStep') else 0)
                    if row:
                        self.assertEqual(values[stage,name,prop],row[stage])
                    for r in presets:
                        field = r[0]
                        expected = r[i+2] if not row else cases[name,field]['baseline']
                        if field==prop and stage!='ModelXML':
                            expected = row['requested']
                        found = values[stage,name,field]
                        if expected!=found:
                            self.assertEqual(float(found),float(expected),(name,prop,field,stage))


if __name__=='__main__':
    unittest.main()
