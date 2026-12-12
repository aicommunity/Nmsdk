"""Physical wire and declaration gates, independent of scientific fixtures."""
import copy
import io
import struct
import unittest

from ..recording_policy import default_policy, validate_policy, wrap_job, unwrap_job, _signed
from ..trace_io import FrameWriter, FrameReader, TraceError, HEADER, MAGIC, MAX_CHUNK


class RecordingPolicyTest(unittest.TestCase):
    def test_preparer_can_create_explicit_legacy_without_overwriting_a_job(self):
        import tempfile,json,contextlib
        from pathlib import Path
        from ..recording_prepare import main
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);source=root/'job.json';output=root/'recorded.json'
            raw=json.dumps(_signed(dict(kind='timelearner_native_probe_job',schema_version=1))).encode()
            source.write_bytes(raw)
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(main([str(source),str(output),'--legacy']),0)
            envelope=json.loads(output.read_bytes());self.assertEqual(envelope['job'],json.loads(raw))
            self.assertEqual(envelope['recording']['format'],'legacy');self.assertEqual(source.read_bytes(),raw)
            previous=output.read_bytes()
            with self.assertRaises(FileExistsError):main([str(source),str(output),'--legacy'])
            self.assertEqual(output.read_bytes(),previous)

    def test_explicit_legacy_rollback_has_distinct_attempt_and_capability(self):
        from ..recording_policy import legacy_policy
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1))
        policy=legacy_policy();envelope=wrap_job(job,policy)
        self.assertEqual(unwrap_job(envelope,['recording-envelope-v1','legacy-recording-v1']),(job,policy))
        self.assertNotEqual(envelope['sha256'],wrap_job(job)['sha256'])
        with self.assertRaisesRegex(ValueError,'capability_missing'):
            unwrap_job(envelope,['recording-envelope-v1','nmrec-v1'])
        from ..trace_io import TraceSessionWriter
        output=io.BytesIO()
        with self.assertRaisesRegex(TraceError,'binary_writer_requires_nmrec_policy'):
            TraceSessionWriter(output,{},policy=policy)
        self.assertEqual(output.getvalue(),b'')
        for key,value in (('codec','deflate-1'),('chunk_bytes',4096),('buffer_bytes',8388608)):
            damaged=copy.deepcopy(policy);damaged[key]=value
            with self.assertRaises(ValueError):validate_policy(damaged)

    def test_envelope_preserves_signed_job_and_is_independent(self):
        job = _signed(dict(kind='timelearner_native_training_job', schema_version=1))
        original = copy.deepcopy(job)
        envelope = wrap_job(job)
        restored, policy = unwrap_job(envelope, ['recording-envelope-v1', 'nmrec-v1'])
        self.assertEqual(restored, original)
        policy['diagnostics']['components'].append('changed')
        self.assertEqual(job, original)
        self.assertEqual(envelope['recording'], default_policy())

    def test_runtime_cannot_silently_fall_back(self):
        envelope = wrap_job(_signed(dict(kind='timelearner_native_probe_job')))
        with self.assertRaisesRegex(ValueError, 'capability_missing'):
            unwrap_job(envelope, [])

    def test_tampering_is_rejected(self):
        envelope = wrap_job(_signed(dict(kind='timelearner_native_probe_job')))
        envelope['job']['duration'] = 7
        with self.assertRaisesRegex(ValueError, 'digest_mismatch'):
            unwrap_job(envelope, ['recording-envelope-v1', 'nmrec-v1'])

    def test_invalid_budgets_types_unknown_fields_and_disabled_required_data(self):
        for key, value in [('chunk_bytes', True), ('chunk_bytes', MAX_CHUNK+1),
                           ('buffer_bytes', 1), ('mandatory_trace', False),
                           ('events', 1), ('schema_version', True), ('unknown', 0)]:
            with self.subTest(key=key, value=value):
                policy = default_policy(); policy[key] = value
                with self.assertRaises(ValueError):
                    validate_policy(policy)

    def test_addressed_diagnostics_require_both_budgets(self):
        policy = default_policy()
        policy['diagnostics']['components'] = ['Neuron.Soma']
        with self.assertRaises(ValueError):
            validate_policy(policy)
        policy['diagnostics'].update(maximum_bytes=1024, maximum_model_seconds=.01)
        self.assertEqual(validate_policy(policy), policy)
        policy['diagnostics']['maximum_model_seconds'] = float('nan')
        with self.assertRaises(ValueError):
            validate_policy(policy)


class RecordingWireTest(unittest.TestCase):
    def wire(self, payload=b'abc'):
        output = io.BytesIO(); writer = FrameWriter(output)
        writer.append(4, payload, stream=2, trial=3, schema=4, revision=5)
        writer.finish()
        return output.getvalue()

    def test_binary64_bits_integer_extremes_and_unicode_roundtrip(self):
        payload = b''.join(struct.pack('<Q', bits) for bits in
            [0, 1<<63, 0x7ff0000000000000, 0xfff0000000000000,
             0x7ff8000000000037, 0xffffffffffffffff]) + 'Нейрон'.encode()
        reader = FrameReader(io.BytesIO(self.wire(payload)))
        frames = list(reader)
        self.assertEqual(frames[0].payload, payload)
        self.assertEqual((frames[0].stream, frames[0].trial, frames[0].revision), (2, 3, 5))
        self.assertTrue(reader.complete)

    def test_each_truncated_prefix_is_incomplete(self):
        wire = self.wire()
        for boundary in range(len(wire)):
            with self.subTest(boundary=boundary):
                reader = FrameReader(io.BytesIO(wire[:boundary]), diagnostic=True)
                list(reader)
                self.assertFalse(reader.complete)
                self.assertIsNotNone(reader.error)
                with self.assertRaises(TraceError):
                    list(FrameReader(io.BytesIO(wire[:boundary])))

    def test_every_single_byte_corruption_is_detected(self):
        wire = self.wire()
        for offset in range(len(wire)):
            damaged = bytearray(wire); damaged[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(TraceError):
                list(FrameReader(io.BytesIO(damaged)))

    def test_compressed_chunk_and_bound(self):
        reader = FrameReader(io.BytesIO(self.wire(b'x'*MAX_CHUNK)))
        self.assertEqual(len(list(reader)[0].payload), MAX_CHUNK)
        with self.assertRaises(TraceError):
            self.wire(b'x'*(MAX_CHUNK+1))

    def test_sequence_and_index_and_terminal(self):
        output, index = io.BytesIO(), io.BytesIO()
        writer = FrameWriter(output, index=index)
        writer.append(2, b'schema'); writer.append(4, b'data'); writer.finish()
        entries = list(struct.iter_unpack('<QQ', index.getvalue()))
        self.assertEqual([x[0] for x in entries], [0, 1, 2])
        self.assertEqual(entries[0][1], len(MAGIC))
        wire = output.getvalue()
        for damaged in (wire+ b'x', wire[:entries[1][1]] + wire[entries[2][1]:]):
            with self.assertRaises(TraceError):
                list(FrameReader(io.BytesIO(damaged)))
        with self.assertRaises(TraceError):
            writer.append(4, b'data')

    def test_short_write_and_flush_failure_poison_writer(self):
        class Short(io.BytesIO):
            def write(self, data):
                return super().write(data[:-1])
        with self.assertRaises(OSError):
            FrameWriter(Short())
        class Flush(io.BytesIO):
            def flush(self):
                raise OSError('disk_full')
        writer = FrameWriter(Flush())
        with self.assertRaises(OSError):
            writer.finish()
        self.assertTrue(writer.failed)
        with self.assertRaises(TraceError):
            writer.append(4, b'x')

    def test_untrusted_size_rejected_before_payload_read(self):
        wire = MAGIC + HEADER.pack(0, 4, 1, 0, 0, 0, 0, MAX_CHUNK+1, 1)
        with self.assertRaisesRegex(TraceError, 'frame_length'):
            list(FrameReader(io.BytesIO(wire)))


if __name__ == '__main__':
    unittest.main()
