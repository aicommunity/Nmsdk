import random
import unittest
from ..native_evidence import measured_wave_plateaus,EvidenceError
from ..streaming_probe import Plateaus,Window


class StreamingProbeTest(unittest.TestCase):
    def test_plateaus_match_original_definition_across_every_possible_chunk_boundary(self):
        rng=random.Random(7122026)
        signals=[[0.,1.,3.,3.,3.,1.,0.],[0.,0.,0.],[3.,3.,1.,3.,3.]]
        signals += [[float(rng.randrange(-2,5)) for _ in range(rng.randrange(3,200))] for _ in range(100)]
        for signal in signals:
            expected=measured_wave_plateaus(signal,.5)
            for boundary in range(len(signal)+1):
                actual=[];detector=Plateaus(.5,lambda first,last,*unused:actual.append((first,last)))
                for part,offset in ((signal[:boundary],0),(signal[boundary:],boundary)):
                    for index,value in enumerate(part,offset):detector.append(value,index,index)
                self.assertEqual(actual,expected)

    def test_isolated_window_tracks_first_maximum_and_interior_candidates(self):
        rng=random.Random(8)
        for _ in range(500):
            signal=[float(rng.randrange(4)) for i in range(30)]
            start,end=3,24;values=signal[start:end+1]
            maximum=max(range(len(values)),key=values.__getitem__);last=maximum
            while last+1<len(values) and values[last+1]==values[maximum]:last+=1
            peak=dict(time=start+maximum,plateau_end=start+last)
            region=Window(dict(channel=0,begin=start,end=end),peak,.5,False)
            for index,value in enumerate(signal):region.append(index,value,index)
            expected=maximum>0 and last+1<len(values) and len(measured_wave_plateaus(values,.5))==1
            try:region.finish_check();actual=True
            except EvidenceError:actual=False
            self.assertEqual(actual,expected)
