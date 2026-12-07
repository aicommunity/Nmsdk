"""Recorded LT columns must stay distinct from soma, including input detail."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from ..native_evidence import EvidenceError
from ..publications.plot_algorithm_trials import render, _index


class ActualPublicationDecisionFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=os.environ.get('TIMELEARNER_FIGURE_SOURCE_MANIFEST')
        thresholds=os.environ.get('TIMELEARNER_FIGURE_DECISION_THRESHOLDS')
        if not source or not thresholds:
            raise unittest.SkipTest('requires actual archived Classic/Branch trial sources')
        cls.source=Path(source);cls.thresholds=json.loads(thresholds)
        cls.spec=json.loads(cls.source.read_bytes())
        chosen={family+'-'+str(position)for family in ('classic-new-foils','branch-new-foils')for position in (4,5)}
        cls.selected=[r for r in cls.spec['trials']if r['id']in chosen]
        if {r['id']for r in cls.selected}!=chosen:
            raise RuntimeError('The declared actual four-observation fixture is missing')

    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name);(self.root/'primary').mkdir()
        self.rows=deepcopy(self.selected);self.original={}
        for row in self.rows:
            p=self.source.parent/row['observation']['path'];raw=p.read_bytes()
            self.assertEqual(len(raw),row['observation']['bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),row['observation']['sha256'])
            dest=self.root/'primary'/(row['id']+'.json');dest.write_bytes(raw)
            row['observation']['path']=dest.relative_to(self.root).as_posix()
            self.original[row['id']]=json.loads(raw)
        self.specification=self.root/'sources.json'
        self.write_specification()

    def write_specification(self):
        self.specification.write_text(json.dumps(dict(self.spec,trials=self.rows))+'\n','utf8')

    def test_recorded_LT_and_native_input_detail_use_each_original_observation(self):
        result=render(self.specification,self.root/'decision',channel_source='lt_potential',
                      decision_thresholds=self.thresholds)
        self.assertFalse(result['classification_recomputed'])
        self.assertEqual(len(result['figures']),4)
        for row in result['figures']:
            original=self.original[row['id']];samples=original['samples'];onset=original['stimulus_onset']
            self.assertEqual(row['plotted_channel_count'],1)
            self.assertEqual(row['soma_count'],len(samples[0]['soma']))
            self.assertNotIn('recorded_soma_maximum_times',row)
            self.assertEqual(row['recorded_channel_descriptor'],original['threshold_potential_source'])
            self.assertEqual(row['relative_spike_times'],[t-onset for t in original['spike_times']])
            detail=row['native_event_detail']
            expected=[[samples[i]['time']-onset,samples[i]['lt_potential'],samples[i]['stimulus']]
                      for i in detail['sample_indices']]
            self.assertEqual(detail['recorded_time_lt_stimulus_rows'],expected)
            self.assertEqual(row['decision_threshold'],self.thresholds[row['case_id']])
            bound=self.root/row['source_observation']['path']
            self.assertEqual(hashlib.sha256(bound.read_bytes()).hexdigest(),row['source_observation']['sha256'])

    def test_legacy_soma_mode_keeps_all_recorded_compartments(self):
        self.rows=[next(r for r in self.rows if r['id']=='classic-new-foils-5')]
        self.write_specification();result=render(self.specification,self.root/'soma')
        row=result['figures'][0];original=self.original[row['id']]
        self.assertEqual(row['soma_count'],4)
        self.assertEqual(row['plotted_channel_count'],4)
        self.assertEqual(row['channel_source'],'soma')
        self.assertNotIn('decision_threshold',row)
        expected=[]
        for channel in range(4):
            values=[s['soma'][channel]for s in original['samples']]
            expected.append(original['samples'][values.index(max(values))]['time']-original['stimulus_onset'])
        self.assertEqual(row['recorded_soma_maximum_times'],expected)

    def test_absent_recorded_LT_is_rejected_before_output_creation(self):
        row=self.rows[0];p=self.root/row['observation']['path'];data=json.loads(p.read_bytes())
        # A corrupt private copy is a refusal fixture, never published as data.
        data['samples'][0].pop('lt_potential');raw=json.dumps(data).encode();p.write_bytes(raw)
        row['observation'].update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        self.write_specification()
        output=self.root/'missing-LT'
        with self.assertRaisesRegex(EvidenceError,'recorded_decision_channel'):
            render(self.specification,output,channel_source='lt_potential',decision_thresholds=self.thresholds)
        self.assertFalse(output.exists())

    def test_thresholds_must_cover_exactly_the_declared_cases(self):
        for name,thresholds in [('absent',None),('foreign',dict(self.thresholds,unrelated=.1)),
                                 ('nan',dict(self.thresholds,**{'classic-new-foils':float('nan')}))]:
            output=self.root/name
            with self.subTest(name=name),self.assertRaises(EvidenceError):
                render(self.specification,output,channel_source='lt_potential',decision_thresholds=thresholds)
            self.assertFalse(output.exists())

    def test_windows_cross_volume_viewer_keeps_an_exact_local_observation_copy(self):
        self.rows=[next(r for r in self.rows if r['id']=='branch-new-foils-5')]
        self.write_specification();output=self.root/'cross-volume'
        result=render(self.specification,output)
        # Exercise the actual index on actual recorded data; only the Windows
        # cross-volume path failure is injected on a Linux test executor.
        with patch('Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials.os.path.relpath',
                   side_effect=ValueError('different Windows mounts')):
            _index(output,result['figures'],observation_root=self.root)
        row=result['figures'][0];copy=row['viewer_observation_copy']
        self.assertEqual(copy['sha256'],row['source_observation']['sha256'])
        self.assertEqual((output/copy['path']).read_bytes(),
                         (self.root/row['source_observation']['path']).read_bytes())
        self.assertIn(copy['path'],(output/'index.html').read_text('utf8'))


if __name__=='__main__':unittest.main()
