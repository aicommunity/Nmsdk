"""Synthetic trials for the restored direct-stem reader."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from .. import common_axone_stem_window as reader
from .. import common_temporal_comparison as common


class StemWindow(TestCase):
    packet = common.packet((20, 130, 330, 520))
    pins = reader.RunPins(*(str(i)*64 for i in range(8)), .25)
    header = b'tick,time,source,lt_output,output,potential,mean\n'

    @classmethod
    def setUpClass(cls):
        def row(i):
            x = int(any(k <= i < k + common.WIDTH for k in cls.packet.ticks))
            y = int(100 <= i < 110 or 632 <= i < 637)
            return f'{i},{i/common.HZ},{x},{y},{y},0.1,0.2\n'
        cls.data = cls.header + ''.join(row(i) for i in range(common.END+1)).encode()

    def test_onsets_and_recording_identity(self):
        def read(slot, pins):
            return reader._trace(self.data, self.packet, slot, pins)
        a = read(0, self.pins)
        b = read(1, self.pins)
        c = read(0, replace(self.pins, command='b'*64))
        self.assertEqual(a.recording, b.recording)
        self.assertNotEqual(a.run, c.run)
        self.assertNotEqual(a.recording, c.recording)
        self.assertEqual(a.output, c.output)
        result = common.measure(a, self.packet, self.pins.graph, .25)
        self.assertEqual(result['spikes'], [100, 632])
        self.assertTrue(result['repeat'])
        self.assertEqual((result['early'], result['late']), (1, 1))

    def test_invalid_records(self):
        for data in (self.data.replace(b'mean', b'source', 1),
                     self.data.replace(b'0,0.0,0,0,0', b'0,0.0,0,1,0', 1),
                     self.data.replace(b'0,0.0,0,0,0', b'0,0.0,1,0,0', 1),
                     self.data.replace(b'0,0.0,', b'1,0.0,', 1),
                     self.data.replace(b'0,0.0,', b'0,0.00005,', 1),
                     self.data.replace(b'0.2', b'nan', 1),
                     self.data.rsplit(b'\n', 2)[0],
                     self.data + b'30001,1.50005,0,0,0,0.1,0.2\n'):
            self.assertNotEqual(data, self.data)
            with self.assertRaises(ValueError):
                reader._trace(data, self.packet, 0, self.pins)

    def test_process_record(self):
        pins = self.pins
        cmd = dict(mode='measure_packet', quota=1, approval=pins.approval, start=1.,
                   exe=pins.binary, case=pins.model, stimulus=pins.stimulus, wall_seconds=10,
                   command=['/bin/Test_PulseLib_StorageComponents',
                            '--gtest_filter=AxoneP8ScientificTrainCal.MeasuresShortDevelopmentBranches',
                            '--gtest_output=xml:/out.xml'])
        closed = dict(rc=0, wall_s=.5)
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)

            def save(name, value):
                data = json.dumps(value).encode()
                (directory/name).write_bytes(data)
                return sha256(data).hexdigest()

            def run(command, result):
                p = replace(pins, command=save('command.json', command),
                            closed=save('closed.json', result))
                reader._execution(directory, p)
                return p

            valid = run(cmd, closed)
            for change in (dict(quota=True), dict(quota=2), dict(approval=None),
                           dict(mode='check_packet'), dict(start=0), dict(command=[])):
                with self.assertRaises(ValueError):
                    run(dict(cmd, **change), closed)
            for change in (dict(rc=1), dict(rc=False), dict(wall_s=11), dict(wall_s=0)):
                with self.assertRaises(ValueError):
                    run(cmd, dict(closed, **change))
            with self.assertRaisesRegex(ValueError, 'stem_digest_closed'):
                reader._execution(directory, valid)
