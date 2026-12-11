import io
import json
import struct
import unittest
from ..recording_histories import HistoryWriter,HistoryReader
from ..recording_policy import default_policy
from ..trace_io import TraceSessionWriter,FrameReader,TraceError


class RecordingHistoriesTest(unittest.TestCase):
    def test_append_prefix_rewrite_signed_zero_and_empty_reset_across_chunks(self):
        output=io.BytesIO();policy=default_policy();policy['chunk_bytes']=4096
        session=TraceSessionWriter(output,dict(synthetic_codec_fixture=True),policy=policy)
        stream=session.register_stream([dict(name='x',units='1',source='fixture')])
        session.begin_trial(stream,dict(trial_id='fixture'))
        writer=HistoryWriter();large=[i/2000 for i in range(10000)]
        histories=[large,[*large,.7],[-0.,*large[1:],.7],[],[-0.,.5]]
        for i,values in enumerate(histories):
            writer.append(session,stream,float(i),stimulus_history=values,spike_history=[])
            session.append_sample(stream,float(i),[0.])
        session.end_observation(stream,complete=True,valid=True,reason='codec_fixture')
        session.end_run(dict(execution='completed'))
        decoder=HistoryReader();row=0;events=[0]*len(histories)
        for frame in FrameReader(io.BytesIO(output.getvalue())):
            self.assertLessEqual(len(frame.payload),4096)
            if frame.kind==5:
                self.assertTrue(decoder.apply(json.loads(frame.payload)));events[row]+=1
            elif frame.kind==4:
                decoder.check_closed()
                got=decoder.values['stimulus_history'];expected=histories[row]
                self.assertEqual(struct.pack('<'+'d'*len(got),*got),struct.pack('<'+'d'*len(expected),*expected))
                row+=1
        self.assertEqual(row,5)
        self.assertGreater(events[0],1)
        self.assertEqual(events[1],1) # Only the appended value is emitted.
        self.assertGreater(events[2],1) # A signed-zero prefix rewrite resets.

    def test_dropped_repeated_reordered_segments_and_incomplete_close_are_rejected(self):
        def part(offset,total=4):
            return dict(kind='event_history_segment',history='stimulus_history',reset=offset==0,
                        offset=offset,total=total,binary64_le=struct.pack('<dd',1.,2.).hex())
        decoder=HistoryReader();decoder.apply(part(0))
        with self.assertRaisesRegex(TraceError,'incomplete'):decoder.check_closed()
        for changed in (part(0),part(3),part(2,5),{**part(2),'history':'spike_history'},
                        {**part(2),'binary64_le':'00'}, {**part(2),'offset':2.}):
            with self.subTest(event=changed),self.assertRaises(TraceError): decoder.apply(changed)
        decoder.apply(part(2));decoder.check_closed()
        with self.assertRaisesRegex(TraceError,'order'):decoder.apply(part(2))


if __name__=='__main__':
    unittest.main()
