import json
from pathlib import Path
import tempfile
import unittest
from ..recording_convert import convert, file_hash, numeric_token
from ..recording_recognition_convert import _bits
from ..recording_observations import load_recorded_observation
from . import test_recorded_observations as fixtures


class RecognitionConversionTest(unittest.TestCase):
    def test_explicit_schemas_roundtrip_every_numeric_bit_and_history(self):
        for schema in (1,2):
            with self.subTest(schema=schema), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                legacy,_ = fixtures.RecordedObservationTest().fixture(root)
                legacy['samples'][0]['stimulus_history'] = [-0.]
                if schema == 2:
                    legacy['schema_version'] = 2
                    legacy['threshold_potential_source'] = 'fixture'
                    for row in legacy['samples']:
                        row['lt_potential'] = -0. if row['time']==0 else .2
                source = root/'legacy.json';source.write_text(json.dumps(legacy),encoding='utf-8')
                target = root/'converted'; original = source.read_bytes()
                args = dict(layout=f'recognition-observation-{schema}',expected_sha256=file_hash(source))
                receipt = convert(source,target,dry_run=True,**args)
                self.assertFalse(target.exists());self.assertEqual(receipt['samples'],3)
                receipt = convert(source,target,**args)
                self.assertEqual(_bits(load_recorded_observation(target/'trial.json')),_bits(legacy))
                self.assertEqual(source.read_bytes(),original)
                self.assertIsNone(receipt['scientific_verdict'])
                self.assertFalse(json.loads((target/'execution.json').read_bytes())['native_execution'])

    def test_invalid_source_and_ambiguous_tokens_create_no_output(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name);legacy,_ = fixtures.RecordedObservationTest().fixture(root)
            legacy['samples'][1]['time'] = 0
            source = root/'bad.json';source.write_text(json.dumps(legacy),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'clock'):
                convert(source,root/'converted',layout='recognition-observation-1',expected_sha256=file_hash(source))
            self.assertFalse((root/'converted').exists())
        for token in ('1_000','１２','1,2.3','nan','1e9999'):
            with self.subTest(token=token), self.assertRaises(ValueError):
                numeric_token(token)
