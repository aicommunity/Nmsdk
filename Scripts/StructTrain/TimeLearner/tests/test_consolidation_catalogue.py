import json
from pathlib import Path
import tempfile
import unittest

from Scripts.StructTrain.TimeLearner import external_archive as archive
from Scripts.StructTrain.TimeLearner.tree_primary_bundle import create
from Scripts.StructTrain.TimeLearner.consolidation_catalogue import find_source, restore_source


class ConsolidationCatalogueTests(unittest.TestCase):
    def fixture(self, root):
        source=root/'source';source.mkdir()
        raw=b'time,stimulus,soma0\r\n0,1,-0.0\r\n0.00005,0,NaN\r\n'
        (source/'trace.csv').write_bytes(raw)
        package=root/'payload';create({'case':source},package)
        ar=root/'archive';ar.mkdir();(ar/'archive.root.json').write_text(json.dumps({
            'kind':'nmsdk_structtrain_external_experiment_archive','schema_version':1,
            'authoritative_root':archive.DEFAULT_ROOT}))
        refs={n:archive.store(package/n,ar) for n in
              ('result.json','bundle/bundle.json','bundle/primary.tar.xz')}
        data=dict(kind='TimeLearner_Data4_host_results_catalogue',schema_version=1,
            source_host='fixture',cases=[dict(case='case-1',original_source_roots={'case':str(source)},
                package_files=refs,restore_spec='result.json')])
        catalogue=root/'catalogue.json';catalogue.write_text(json.dumps(data))
        return source,raw,ar,catalogue,data

    def test_real_archive_restoration_and_declared_expansion_limit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve();source,raw,ar,cat,data=self.fixture(root)
            with self.assertRaisesRegex(ValueError,'expansion_budget'):
                restore_source(cat,str(source/'trace.csv'),root/'too-small',archive_root=ar,
                               maximum_expanded_bytes=1)
            self.assertFalse((root/'too-small').exists())
            result=restore_source(cat,str(source/'trace.csv'),root/'restored',archive_root=ar)
            self.assertEqual(Path(result['restored_path']).read_bytes(),raw)
            self.assertEqual((source/'trace.csv').read_bytes(),raw)
            self.assertEqual(result['restoration']['archive_members_verified'],1)
            self.assertIsNone(result['scientific_verdict'])
            with self.assertRaisesRegex(ValueError,'member_not_recorded'):
                restore_source(cat,str(source/'absent.csv'),root/'absent',archive_root=ar)
            self.assertFalse((root/'absent').exists())

    def test_windows_path_matching_ambiguity_and_parent_escape(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve();source,raw,ar,cat,data=self.fixture(root)
            case=data['cases'][0];case['original_source_roots']={'case':'D:/Projects/OldCase'}
            cat.write_text(json.dumps(data))
            found=find_source(cat,'d:\\projects\\oldcase\\trace.csv')
            self.assertEqual(found['restored_member'],'case/trace.csv')
            with self.assertRaisesRegex(ValueError,'source_path'):
                find_source(cat,'D:/Projects/OldCase/../other')
            data['cases'].append(dict(case,case='case-2'));cat.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'ambiguous'):
                find_source(cat,'D:/Projects/OldCase/trace.csv')
            self.assertEqual(find_source(cat,'D:/Projects/OldCase/trace.csv',case_id='case-2')['case'],'case-2')

    def test_corrupt_primary_object_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve();source,raw,ar,cat,data=self.fixture(root)
            ref=data['cases'][0]['package_files']['bundle/primary.tar.xz']
            (ar/ref['object']).write_bytes(b'corrupt')
            with self.assertRaises((ValueError,RuntimeError)):
                restore_source(cat,str(source),root/'restore',archive_root=ar)
            self.assertFalse((root/'restore').exists())


if __name__=='__main__':unittest.main()
