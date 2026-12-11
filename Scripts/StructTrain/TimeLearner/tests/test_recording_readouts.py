import hashlib
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from ..artifact_ref import ArtifactResolver
from ..recording_readouts import iter_lt_readouts
from ..trace_io import TraceSessionWriter, iter_trace_records


class RecordingReadoutsTest(unittest.TestCase):
    def fixture(self, root, *, mask=5, unavailable=float('nan'), time=0., binding=None, closure=False):
        path=root/'recording.nmrec'
        with path.open('xb') as data:
            s=TraceSessionWriter(data,dict(synthetic_codec_fixture=True))
            v=s.register_stream([dict(name=n,units='model_units_SI_unverified',source='$.LTZone.'+p)
                for n,p in zip(('lt_potential','lt_output','lt_threshold'),('Potential','Output','Threshold'))])
            m=s.register_stream([dict(name='lt_available',units='bitmask_potential1_output2_threshold4',source='$.LTZone')],value_type='int32')
            nan=struct.unpack('<d',bytes.fromhex('0123456789abf87f'))[0]
            for i in range(3):
                identity=dict(physical_trial_id='physical-'+str(i),role='lt_readout',availability_stream=m,
                    source_scope='relative_to_native_neuron',sample_phase='native_after_children',source_available=True,
                    source_class='NPulseLTZoneCommon',potential_external=False)
                s.begin_trial(v,identity,model_revision='a'*64)
                s.begin_trial(m,dict(identity,role='lt_readout_availability',values_stream=v if binding is None else binding),model_revision='a'*64)
                s.append_sample(v,-0.,[-0.,unavailable,.011])
                s.append_sample(m,time,[mask])
                s.append_sample(v,.0005,[nan,1.,.012])
                s.append_sample(m,.0005,[7])
                s.end_observation(v,complete=False,valid=False,reason='source_changed' if closure else 'cancelled')
                s.end_observation(m,complete=False,valid=False,reason='cancelled')
            s.end_run(dict(execution='cancelled'))
        return ArtifactResolver(root,[dict(path=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())])

    def test_exact_readouts_unavailable_and_censored_status_share_one_index(self):
        with tempfile.TemporaryDirectory() as name:
            resolver=self.fixture(Path(name),time=-0.)
            try:
                with patch('Scripts.StructTrain.TimeLearner.artifact_ref.iter_trace_records',wraps=iter_trace_records) as scan:
                    for i in range(3):
                        rows=list(iter_lt_readouts(resolver,'recording.nmrec','physical-'+str(i)))
                        self.assertEqual(len(rows),3)
                        first,second,closed=rows
                        self.assertEqual(first['availability'],5)
                        self.assertIsNone(first['values'][1]);self.assertTrue(math.isnan(first['raw_values'][1]))
                        self.assertEqual(struct.pack('<dd',first['time'],first['values'][0]),bytes.fromhex('0000000000000080')*2)
                        self.assertEqual(struct.pack('<d',second['raw_values'][0]),bytes.fromhex('0123456789abf87f'))
                        self.assertTrue(math.isnan(second['values'][0]))
                        self.assertEqual(first['sources'],('$.LTZone.Potential','$.LTZone.Output','$.LTZone.Threshold'))
                        self.assertFalse(closed['status']['complete']);self.assertFalse(closed['status']['valid'])
                        self.assertIsNone(closed['scientific_verdict'])
                    self.assertEqual(scan.call_count,1)
            finally:resolver.close()

    def test_clock_mask_binding_and_closure_are_not_guessed(self):
        for kwargs,reason in ((dict(time=0.),'timestamp'),(dict(mask=8,time=-0.),'mask'),
                (dict(unavailable=0.,time=-0.),'unavailable'),(dict(binding=999,time=-0.),'binding'),
                (dict(closure=True,time=-0.),'closure')):
            with self.subTest(reason=reason),tempfile.TemporaryDirectory() as name:
                resolver=self.fixture(Path(name),**kwargs)
                try:
                    with self.assertRaisesRegex(ValueError,reason):
                        list(iter_lt_readouts(resolver,'recording.nmrec','physical-0'))
                finally:resolver.close()

    def test_missing_readouts_are_unavailable_not_an_empty_success(self):
        with tempfile.TemporaryDirectory() as name:
            resolver=self.fixture(Path(name),time=-0.)
            try:
                with self.assertRaisesRegex(ValueError,'not_recorded'):
                    list(iter_lt_readouts(resolver,'recording.nmrec','missing'))
            finally:resolver.close()


if __name__=='__main__':unittest.main()
