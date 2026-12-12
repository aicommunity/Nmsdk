import io
import struct
import unittest
from ..recording_policy import default_policy
from ..trace_io import TraceSessionWriter, iter_trace_records, TraceError, FrameWriter


class RecordingSessionTest(unittest.TestCase):
    def test_metadata_full_vector_scan_falls_back_for_aligned_mixed_tiling(self):
        from ..trace_io import FrameReader,PART
        output,writer,stream=self.writer(5)
        for i in range(3):writer.append_sample(stream,float(i),[float(i)]*5)
        writer.end_observation(stream,complete=True,valid=True,reason='closed');writer.end_run({'execution':'completed'})
        def part(row,offset,count):
            payload=PART.pack(row,float(row),offset,5,count)+struct.pack('<'+'d'*count,*([float(row)]*count))
            return struct.pack('<I',len(payload))+payload
        # 80 + (56+64) + (56+64) = 320, divisible by the full-vector stride.
        mixed=part(0,0,5)+part(1,0,2)+part(1,2,3)+part(2,0,2)+part(2,2,3)
        self.assertEqual(len(mixed)%80,0)
        changed=io.BytesIO();physical=FrameWriter(changed)
        for frame in FrameReader(io.BytesIO(output.getvalue())):
            physical.append(frame.kind,mixed if frame.kind==4 else frame.payload,stream=frame.stream,
                            trial=frame.trial,schema=frame.schema,revision=frame.revision)
        physical.finish();raw=changed.getvalue()
        full=list(iter_trace_records(io.BytesIO(raw)))
        metadata=list(iter_trace_records(io.BytesIO(raw),include_sample_tiles=False))
        self.assertEqual(metadata,[r for r in full if r['kind']!='sample_tile'])
        self.assertEqual(metadata[-1]['samples'],3)

    def test_tiled_timestamp_bits_are_checked_across_frames_in_both_projections(self):
        from ..trace_io import FrameReader
        output=io.BytesIO();policy=default_policy();policy['chunk_bytes']=4096
        writer=TraceSessionWriter(output,{'run_id':'timestamp-parts'},policy=policy)
        stream=writer.register_stream([dict(name='matrix',source='fixture',units='raw')],dimensions=[2,1000])
        writer.begin_trial(stream,{'trial_id':'wide'});writer.append_sample(stream,-0.,list(range(2000)))
        writer.end_observation(stream,complete=True,valid=True,reason='closed');writer.end_run({'execution':'completed'})
        broken=io.BytesIO();physical=FrameWriter(broken);tiles=0
        for frame in FrameReader(io.BytesIO(output.getvalue())):
            payload=frame.payload
            if frame.kind==4:
                tiles+=1
                if tiles==2:payload=payload[:12]+struct.pack('<d',0.)+payload[20:]
            physical.append(frame.kind,payload,stream=frame.stream,trial=frame.trial,
                            schema=frame.schema,revision=frame.revision)
        physical.finish();self.assertGreater(tiles,1)
        for include in (True,False):
            with self.subTest(include=include),self.assertRaisesRegex(TraceError,'sample_tile_timestamp'):
                list(iter_trace_records(io.BytesIO(broken.getvalue()),include_sample_tiles=include))

    def test_metadata_projection_keeps_exact_validated_records_and_counts(self):
        for scalar in ('float64','int32'):
            with self.subTest(scalar=scalar):
                output=io.BytesIO();policy=default_policy();policy['chunk_bytes']=4096
                writer=TraceSessionWriter(output,{'run_id':'metadata'},policy=policy)
                stream=writer.register_stream([dict(name='matrix',source='fixture',units='raw')],
                                             value_type=scalar,dimensions=[2,1000])
                writer.begin_trial(stream,{'trial_id':'tiled'})
                writer.append_sample(stream,-0.,list(range(2000)))
                writer.end_observation(stream,complete=False,valid=False,reason='cancelled')
                writer.end_run({'execution':'cancelled'})
                raw=output.getvalue()
                full=list(iter_trace_records(io.BytesIO(raw)))
                metadata=list(iter_trace_records(io.BytesIO(raw),include_sample_tiles=False))
                self.assertEqual(metadata,[r for r in full if r['kind']!='sample_tile'])
                self.assertEqual(metadata[-1]['samples'],1)
                with self.assertRaisesRegex(TraceError,'sample_projection_mode'):
                    list(iter_trace_records(io.BytesIO(raw),diagnostic=True,include_sample_tiles=False))

    def test_metadata_projection_rejects_rehashed_bad_tile_and_truncated_footer(self):
        from ..trace_io import FrameReader
        output,writer,stream=self.writer(17)
        writer.append_sample(stream,0.,[0.]*17)
        writer.end_observation(stream,complete=True,valid=True,reason='closed')
        writer.end_run({'execution':'completed'})
        raw=output.getvalue();broken=io.BytesIO();physical=FrameWriter(broken)
        for frame in FrameReader(io.BytesIO(raw)):
            payload=frame.payload
            if frame.kind==4:
                payload=payload[:4]+struct.pack('<Q',1)+payload[12:]
            physical.append(frame.kind,payload,stream=frame.stream,trial=frame.trial,
                            schema=frame.schema,revision=frame.revision)
        physical.finish()
        for source in (broken.getvalue(),raw[:-1]):
            with self.subTest(rehashed=source==broken.getvalue()),self.assertRaises(TraceError):
                list(iter_trace_records(io.BytesIO(source),include_sample_tiles=False))

    def test_matrix_shape_is_metadata_and_large_rows_remain_tiled(self):
        output=io.BytesIO();writer=TraceSessionWriter(output,{'synthetic_codec_fixture':True})
        stream=writer.register_stream([dict(name='matrix',source='fixture',units='raw')],
                                     value_type='int32',dimensions=[257,1024])
        writer.begin_trial(stream,{'trial_id':'wide-matrix'})
        values=range(-131584,131584)
        writer.append_sample(stream,-0.,values)
        writer.end_observation(stream,complete=False,valid=False,reason='fixture');writer.end_run({'execution':'completed'})
        rows=list(iter_trace_records(io.BytesIO(output.getvalue())))
        tiles=[r for r in rows if r['kind']=='sample_tile']
        self.assertGreater(len(tiles),1)
        digest=b''.join(r['values'] for r in tiles)
        self.assertEqual(digest,struct.pack('<'+'i'*len(values),*values))
        schema=next(r['value'] for r in rows if r['kind']=='record' and r['type']==2)
        self.assertEqual(schema['dimensions'],[257,1024]);self.assertEqual(len(schema['channels']),1)

    def writer(self, width=17, scalar='float64'):
        output = io.BytesIO(); policy = default_policy(); policy['chunk_bytes'] = 4096
        writer = TraceSessionWriter(output, {'run_id': 'test'}, policy=policy)
        channels = [dict(name=str(i), source='native', units='model_units_SI_unverified') for i in range(width)]
        stream = writer.register_stream(channels, value_type=scalar)
        writer.begin_trial(stream, {'trial_id': 'first'})
        return output, writer, stream

    def test_many_chunks_and_reset_keep_actual_times_and_counts(self):
        output, writer, stream = self.writer()
        for row in range(1000):
            writer.append_sample(stream, row/20000, [float(row)]*17)
        writer.end_observation(stream, complete=True, valid=True, reason='window_closed')
        writer.begin_trial(stream, {'trial_id': 'after_reset'}, revision=1)
        writer.append_sample(stream, -0., [-0.]*17)
        writer.end_observation(stream, complete=False, valid=False, reason='cancelled')
        writer.end_run({'execution': 'cancelled'})
        records = list(iter_trace_records(io.BytesIO(output.getvalue())))
        rows = [r for r in records if r['kind']=='sample_tile']
        self.assertEqual(len(rows), 1001)
        self.assertEqual(rows[900]['time'], 900/20000)
        self.assertEqual(rows[-1]['values'], struct.pack('<d', -0.)*17)
        self.assertEqual(rows[-1]['trial'], 2)
        self.assertTrue(records[-1]['lifecycle_closed'])
        self.assertEqual(records[-1]['samples'], 1001)

    def test_int32_values_are_not_cast_through_double(self):
        output, writer, stream = self.writer(2, 'int32')
        writer.append_sample(stream, .1, [-2**31, 2**31-1])
        writer.end_observation(stream, complete=True, valid=True, reason='closed')
        writer.end_run({'execution': 'completed'})
        rows = list(iter_trace_records(io.BytesIO(output.getvalue())))
        tile = next(r for r in rows if r['kind']=='sample_tile')
        self.assertEqual(struct.unpack('<ii', tile['values']), (-2**31, 2**31-1))

    def test_wide_sample_is_tiled_without_missing_or_repeating_columns(self):
        output = io.BytesIO(); writer = TraceSessionWriter(output, {'run_id': 'wide'})
        stream = writer.register_stream([dict(name=str(i), source='native', units='raw') for i in range(700)])
        writer.begin_trial(stream, {'trial_id': 'wide'})
        # Force early batch flushing/tiling below the declared maximum chunk size.
        writer.policy['chunk_bytes'] = 4096
        writer.append_sample(stream, 1., list(map(float, range(700))))
        writer.end_observation(stream, complete=True, valid=True, reason='closed')
        writer.end_run({'execution': 'completed'})
        tiles = [r for r in iter_trace_records(io.BytesIO(output.getvalue())) if r['kind']=='sample_tile']
        self.assertEqual(len(tiles), 2)
        self.assertEqual(tiles[0]['offset'], 0)
        self.assertEqual(tiles[1]['offset'], len(tiles[0]['values'])//8)
        self.assertEqual(b''.join(t['values'] for t in tiles), struct.pack('<700d', *range(700)))

    def test_physical_footer_does_not_manufacture_semantic_completeness(self):
        output = io.BytesIO(); writer = FrameWriter(output); writer.finish()
        with self.assertRaisesRegex(TraceError, 'semantic_incomplete'):
            list(iter_trace_records(io.BytesIO(output.getvalue())))

    def test_open_observation_cannot_close_run(self):
        _, writer, _ = self.writer()
        with self.assertRaises(TraceError):
            writer.end_run({'execution': 'completed'})

    def test_truncated_diagnostic_is_not_a_complete_run(self):
        output, writer, stream = self.writer()
        writer.append_sample(stream, 0., [0.]*17)
        writer._flush()
        rows = list(iter_trace_records(io.BytesIO(output.getvalue()), diagnostic=True))
        self.assertFalse(rows[-1]['physical_complete'])
        self.assertFalse(rows[-1]['lifecycle_closed'])
        self.assertIsNone(rows[-1]['scientific_verdict'])

    def test_semantically_corrupt_prefix_remains_explicitly_incomplete(self):
        output,writer,stream=self.writer(1)
        writer.append_sample(stream,0.,[0.]);writer._flush()
        writer.writer.append(8,b'not_a_supported_artifact',stream=stream,schema=stream,trial=1)
        records=list(iter_trace_records(io.BytesIO(output.getvalue()),diagnostic=True))
        self.assertEqual(records[-1]['samples'],1)
        self.assertIn('member_identity_or_header',records[-1]['error'])
        self.assertFalse(records[-1]['lifecycle_closed'])
