import json
import struct
import tempfile
import unittest
from pathlib import Path
from ..recording_convert import convert, file_hash
from ..trace_io import probe_rows, iter_trace_records, TraceError


class RecordingConversionTest(unittest.TestCase):
    def test_unprepared_empty_probe_keeps_declared_header_without_baseline_or_context(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);source=root/'rejected.csv';source.write_bytes(b'time,stimulus,soma0,soma1\r\n')
            packet=dict(kind='timelearner_native_probe_evidence',evidence_schema_version=2,native_status='rejected',
                observation=None,requested_specification=dict(trial_id='unprepared',baseline=[]))
            path=root/'packet.json';path.write_text(json.dumps(packet))
            result=convert(source,root/'converted',layout='native-probe-csv',expected_sha256=file_hash(source),packet_path=path)
            self.assertEqual(result['channels'],3);self.assertEqual(result['samples'],0)
            with (root/'converted/recording.nmrec').open('rb') as data:records=list(iter_trace_records(data))
            schema=next(r['value'] for r in records if r.get('type')==2)
            self.assertEqual([c['name'] for c in schema['channels']],['stimulus','soma0','soma1'])
            closure=next(r['value'] for r in records if r.get('type')==7)
            self.assertFalse(closure['complete']);self.assertFalse(closure['valid']);self.assertEqual(closure['packet'],packet)

    def test_probe_bit_roundtrip_and_explicit_reference(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            source = root/'probe.csv'
            source.write_bytes(b'time,stimulus,soma0\r\n0,1,-0\r\n0.0005,0,1.2345678901234567\r\n')
            packet = dict(kind='timelearner_native_probe_evidence', evidence_schema_version=2,
                          native_status='completed', observation=dict(sample_count=2, complete=True, valid=True,
                          specification=dict(trial_id='native-trial', baseline=[0.])))
            packet_path = root/'packet.json'; packet_path.write_text(json.dumps(packet), encoding='utf-8')
            source_hash = file_hash(source)
            receipt = convert(source, root/'converted', layout='native-probe-csv',
                              expected_sha256=source_hash, packet_path=packet_path)
            rows = list(probe_rows(root/'converted/recording.nmrec', packet))
            self.assertEqual(rows[0], ['time', 'stimulus', 'soma0'])
            self.assertEqual(rows[2][2], 1.2345678901234567)
            self.assertEqual(receipt['samples'], 2)
            self.assertEqual(file_hash(source), source_hash)
            ref = dict(kind='nmsdk_trace_reference', schema_version=1, container='recording.nmrec',
                       stream=1, packet_trial_id='native-trial')
            (root/'converted/probe.nmtrace').write_text(json.dumps(ref), encoding='utf-8')
            self.assertEqual(list(probe_rows(root/'converted/probe.csv', packet)), rows)
            self.assertEqual(list(probe_rows(root/'converted/probe.nmtrace', packet)), rows)
            ref['container']='../probe.csv'
            (root/'converted/probe.nmtrace').write_text(json.dumps(ref), encoding='utf-8')
            with self.assertRaisesRegex(TraceError, 'escape'):
                list(probe_rows(root/'converted/probe.csv', packet))

    def test_statistic_dry_run_does_not_create_output_or_claim_window(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root); source=root/'stat.txt'
            source.write_text('0 0,0 -0,0 1,5\n1 0,1 2,0 3,5\n', encoding='utf-8')
            output=root/'converted'
            result=convert(source, output, layout='index-time-values', width=2, units='V',
                           expected_sha256=file_hash(source), dry_run=True)
            self.assertFalse(output.exists()); self.assertIsNone(result['scientific_verdict'])
            convert(source, output, layout='index-time-values', width=2, units='V', expected_sha256=file_hash(source))
            with (output/'recording.nmrec').open('rb') as stream:
                observations=[r for r in iter_trace_records(stream) if r.get('type')==7]
            self.assertFalse(observations[0]['value']['complete'])

    def test_hash_nonfinite_ragged_and_clock_errors_preserve_source(self):
        for contents in ('0 1\n0 2\n', '0 NaN\n', '0 1 2\n', 'damaged\n'):
            with self.subTest(contents=contents), tempfile.TemporaryDirectory() as root:
                root=Path(root); source=root/'stat.txt'; source.write_text(contents)
                before=source.read_bytes()
                with self.assertRaises(ValueError):
                    convert(source, root/'converted', layout='time-values', width=1,
                            expected_sha256=file_hash(source), units='1')
                self.assertEqual(source.read_bytes(), before)
                self.assertFalse((root/'converted').exists())
        with tempfile.TemporaryDirectory() as root:
            source=Path(root)/'stat.txt'; source.write_text('0 1\n')
            with self.assertRaisesRegex(TraceError, 'hash_mismatch'):
                convert(source, Path(root)/'converted', layout='time-values', width=1, expected_sha256='0'*64)

    def test_integer_matrix_keeps_shape_type_extremes_and_timestamp_bits(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);source=root/'matrix.txt'
            values=[-2147483648,2147483647,0,17]*70000
            source.write_text('-0 '+' '.join(map(str,values))+'\n',encoding='utf-8')
            receipt=convert(source,root/'converted',layout='time-values',width=len(values),
                expected_sha256=file_hash(source),value_type='int32',dimensions=[70000,4],units='1')
            self.assertEqual(receipt['value_type'],'int32')
            count=tiles=0
            with (root/'converted/recording.nmrec').open('rb') as stream:
                for r in iter_trace_records(stream):
                    if r.get('type')==2:
                        self.assertEqual(r['value']['dimensions'],[70000,4])
                        self.assertEqual(r['value']['value_type'],'int32')
                    if r['kind']=='sample_tile':
                        self.assertEqual(struct.pack('<d',r['time']),struct.pack('<d',-0.))
                        decoded=struct.unpack('<'+'i'*(len(r['values'])//4),r['values'])
                        self.assertEqual(list(decoded),values[count:count+len(decoded)])
                        count+=len(decoded);tiles+=1
            self.assertEqual(count,len(values));self.assertGreater(tiles,1)

    def test_integer_corruption_units_and_shape_refuse_before_output(self):
        for token,units,dimensions in [('1.0','1',[1]),('2147483648','1',[1]),
                                      ('NaN','1',[1]),('1','unknown',[1]),('1','1',[2])]:
            with self.subTest(token=token,units=units,dimensions=dimensions),tempfile.TemporaryDirectory() as name:
                root=Path(name);source=root/'matrix.txt';source.write_text('0 '+token+'\n')
                with self.assertRaises(ValueError):
                    convert(source,root/'converted',layout='time-values',width=1,
                        expected_sha256=file_hash(source),value_type='int32',dimensions=dimensions,units=units)
                self.assertFalse((root/'converted').exists())

    def test_probe_ambiguous_json_and_boolean_counters_refuse_before_output(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);source=root/'probe.csv';source.write_text('time,stimulus,soma0\n0,1,0\n')
            packet=dict(kind='timelearner_native_probe_evidence',evidence_schema_version=2,native_status='completed',
                observation=dict(complete=True,valid=True,sample_count=1,specification=dict(trial_id='fixture',baseline=[0.])))
            variants=[json.dumps(packet).replace('"evidence_schema_version": 2','"evidence_schema_version": 1,"evidence_schema_version": 2'),
                json.dumps(packet).replace('"sample_count": 1','"sample_count": true'),
                json.dumps(packet).replace('"complete": true','"complete": "true"')]
            for i,text in enumerate(variants):
                path=root/'packet.json';path.write_text(text)
                with self.subTest(case=i),self.assertRaises(ValueError):
                    convert(source,root/('output'+str(i)),layout='native-probe-csv',
                            expected_sha256=file_hash(source),packet_path=path)
                self.assertFalse((root/('output'+str(i))).exists())
