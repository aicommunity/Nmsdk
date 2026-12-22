"""Synthetic negative controls for ordinary Packet25 project recordings."""
import gzip
from hashlib import sha256
import json
import struct
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from .. import packet_project_reader as rd
from ..packet_project_worker import sha


class OrdinaryRecording(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'raw').mkdir()
        self.file = self.root / 'task.json'
        self.trace = self.root / 'raw/test.gz'
        self.model = dict(threshold=.5, request={'center': [20, 100, 270, 520]})
        frozen = json.dumps(self.model)
        target = self.model['request']['center']
        task = dict(train=False, method='A', node=17, binary='a'*64, model=frozen,
                    target=target, inputs=[target], calibration=[])
        self.file.write_text(json.dumps(task))
        initial = dict(component='NNeuronAxoneTimeLearner', PacketMode='1',
                       PacketTarget=json.dumps(target), PacketInputs=json.dumps([target]),
                       PacketCalibration='[]', PacketModel=frozen, IsNeedToTrain='0')
        (self.root / 'initial.json').write_text(json.dumps(initial))
        doc = ET.Element('SaveProperties')
        node = ET.SubElement(ET.SubElement(ET.SubElement(doc, 'Model'), 'Components'),
                             'Learner', Class=initial.pop('component'))
        params = ET.SubElement(node, 'Parameters')
        for k, v in dict(initial, PacketWindows='1', PacketPhase='Done', PacketError='',
                         PacketResponses='[[544]]', PacketSpikes='1').items():
            ET.SubElement(params, k).text = v
        ET.ElementTree(doc).write(self.root / 'Parameters_00.xml')
        self.header = dict(request=self.model['request'], revision='b'*64, version=1,
                           frequency=rd.cm.HZ, samples=rd.COUNT)
        self.prefix = rd.WINDOW.pack(3, 0, .5, *rd.cm.packet(tuple(target)).isi)
        self.samples = bytearray().join(rd.ROW.pack(i/20000, any(x<=i<x+20 for x in target),
                                                    i == 544, .12, .5) for i in range(rd.COUNT))

    def observe(self):
        data = json.dumps(self.header).encode()+b'\n'+self.prefix+self.samples
        self.trace.write_bytes(gzip.compress(data, compresslevel=1))
        usage = dict(code=0, pid=1, start=1., node=17, binary='a'*64, task=sha(self.file),
                     parameters=sha(self.root/'Parameters_00.xml'), initial=sha(self.root/'initial.json'),
                     raw=[dict(name='test', sha=sha256(data).hexdigest(), bytes=len(data))])
        (self.root/'usage.json').write_text(json.dumps(usage))
        return rd.observation(self.root, self.file)

    def test_trace(self):
        rows, _, _, _ = self.observe()
        self.assertEqual(rows[0].output[544], 1.)

    def test_physical_recording_with_fifth_pulse(self):
        times = [20, 120, 171, 522, 620]
        inputs = dict(version=2, windows=[times])
        job = rd.read(self.file)
        job['inputs'] = inputs
        self.file.write_text(json.dumps(job))
        initial = rd.read(self.root/'initial.json')
        initial['PacketInputs'] = json.dumps(inputs)
        (self.root/'initial.json').write_text(json.dumps(initial))
        path = self.root/'Parameters_00.xml'
        xml = ET.parse(path)
        xml.find('.//PacketInputs').text = json.dumps(inputs)
        xml.write(path)
        self.header['version'] = 3
        isi = [(t-p)/20000 for p,t in zip([0]+times,times)]
        self.prefix = struct.pack('>iidi5d',3,0,.5,5,*isi)
        self.samples = bytearray().join(rd.ROW.pack(i/20000, any(x<=i<x+20 for x in times),
                                                    i==544,.12,.5) for i in range(rd.COUNT))
        rows, _, _, _ = self.observe()
        self.assertEqual(rows[0].isi, tuple(isi))
        self.assertEqual(rows[0].output[544], 1.)  # An early event is valid data.
        self.samples.extend(b'bad')
        with self.assertRaisesRegex(ValueError, 'unexpected trailing'):
            self.observe()
        del self.samples[-3:]
        rd.ROW.pack_into(self.samples, 639*rd.ROW.size, 639/20000, 0, 0, .12, .5)
        with self.assertRaisesRegex(ValueError, 'physical waveform'):
            self.observe()
        self.prefix = struct.pack('>iidi5d',3,0,.5,4,*isi)
        with self.assertRaisesRegex(ValueError, 'physical interval count'):
            self.observe()

    def test_stability_mode_must_be_present(self):
        job = rd.read(self.file)
        job['robust'] = True
        self.file.write_text(json.dumps(job))
        with self.assertRaisesRegex(ValueError, 'stability disabled'):
            self.observe()

    def test_censored(self):
        del self.samples[-rd.ROW.size:]
        with self.assertRaisesRegex(ValueError, 'windows'):
            self.observe()

    def test_wrong_width(self):
        rd.ROW.pack_into(self.samples, 39*rd.ROW.size, 39/20000, 0, 0, .12, .5)
        with self.assertRaisesRegex(ValueError, 'realized input'):
            self.observe()

    def test_threshold_drift(self):
        rd.ROW.pack_into(self.samples, 544*rd.ROW.size, 544/20000, 0, 1, .12, .51)
        with self.assertRaisesRegex(ValueError, 'threshold changed'):
            self.observe()

    def test_unreported_spike(self):
        rd.ROW.pack_into(self.samples, 550*rd.ROW.size, 550/20000, 0, 1, .12, .5)
        with self.assertRaisesRegex(ValueError, 'output mismatch'):
            self.observe()
