"""Synthetic reader faults are component tests, never Native/P6 admission."""
import copy
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import robustness_window_reader as reader


def load(name, path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


SOURCE=Path(os.environ['AXONE_READER_SOURCE_ROOT'])
sys.path.insert(0,str(SOURCE))
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
CODEC=load('reader_canonical_codec',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py')
EVENTS=load('reader_actual_event_accumulator',SOURCE/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15LongStreamReadout.py').EventAccumulator


def scalar(value):
    return {'binding':False,'data':{'type':'binary64','value':struct.pack('>d',value).hex()}}


def lines(window, source_ticks, neuron_ticks=(), lt_ticks=None, terminal_censored=False):
    yield ','.join(reader.FIELDS)+'\n'
    lt_ticks=neuron_ticks if lt_ticks is None else lt_ticks
    for tick in range(window['maximum_samples']):
        high=any(start<=tick<start+20 for start in source_ticks)
        neuron=any(start<=tick<start+4 for start in neuron_ticks)
        lt=any(start<=tick<start+4 for start in lt_ticks)
        path=terminal_censored and tick>=window['local_end_tick']-2
        row=[tick,(window['clock_origin_tick']+tick)/20000,int(high),int(path),0,0,0,
             .01,.02,.03,.04,.05,.1,int(lt),int(neuron)]
        yield ','.join(str(v) for v in row)+'\n'


def fixture(onsets=(20,100,260,500), end=800, origin=0, **signals):
    tree={'nodes':[{'path':'$','class':'NAxoneTreeChain','parameters':{}}]}
    receiver={'nodes':[{'path':'$','class':'NPulseNeuron','parameters':{}},
                       {'path':'$.LTZone','parameters':{'Threshold':scalar(.25)}}]}
    def typed(model):return {'valid':True,'diagnostics':[],'model':model,'sha256':canonical(model)}
    identity={'kind':'axone_external_probe_model','schema_version':1,'frequency_hz':20000,
        'root_order':['DatasetMatrix','Axon','Neuron'],
        'paths':[{'id':f'axon_p{i}','port':f'p{i}','bank':f'Dendrite{i}_1','soma':f'Soma{i}'} for i in range(1,5)],
        'source':{'nodes':[{'path':'$','class':'NPulseGeneratorTransit','frequency_hz':'20000','parameters':
            {'Amplitude':scalar(1.),'PulseLength':scalar(.001),'FrequencyDeviation':scalar(0.),
             'UseTransitSignal':{'binding':False,'data':{'type':'boolean','value':False}},
             'UsePatternOutput':{'binding':False,'data':{'type':'boolean','value':False}}}}]},
        'tree_sha256':canonical(tree),'receiver_sha256':canonical(receiver)}
    w={'id':'fixture_w0','clock_origin_tick':origin,'end_tick':origin+end,'local_end_tick':end,
       'maximum_samples':end+1,'expected_local_source_ticks':list(onsets),
       'expected_absolute_source_ticks':[origin+t for t in onsets],'reset_before_window':True}
    physical={'identity':identity,'tree_model_identity':typed(tree),'receiver_model_identity':typed(receiver),
              'tree_model_identity_after':typed(tree),'receiver_model_identity_after':typed(receiver)}
    acc={name:EVENTS() for name in reader.DIGITAL}
    raw=list(lines(w,onsets,**signals))
    for tick,line in enumerate(raw[1:]):
        values=dict(zip(reader.FIELDS,map(float,line.split(','))))
        for name,value in acc.items():value.sample(tick,values[name])
    observed={name:a.finish(end+1) for name,a in acc.items()}
    physical.update(source_events=observed['source'],terminal_events=[observed[f'path{i}'] for i in range(1,5)],
                    neuron_events=observed['neuron_output'])
    return w,physical,{'identity':copy.deepcopy(identity),'threshold':.25},raw


def frame(folder, raw):
    payload=raw.encode();stored=bytearray(b'AXQCF001');count=0
    for offset in range(0,len(payload),65536):
        block=payload[offset:offset+65536];packed=struct.pack('>I',len(block))+zlib.compress(block)
        stored.extend(struct.pack('>I',len(packed)));stored.extend(packed);count+=1
    p=folder/'trace.csv.qcf';p.write_bytes(stored)
    return {'path':p.name,'encoding':'qt-qcompress-frames-v1','frame_raw_limit':65536,'frame_count':count,
        'raw_bytes':len(payload),'raw_sha256':hashlib.sha256(payload).hexdigest(),
        'stored_bytes':len(stored),'stored_sha256':hashlib.sha256(stored).hexdigest()}


class WindowReaderTests(unittest.TestCase):
    def setUp(self):self.w,self.p,self.lock,self.raw=fixture(neuron_ticks=(600,))
    def audit(self,raw=None,w=None,p=None,lock=None):
        return reader.audit_lines(self.raw if raw is None else raw,self.w if w is None else w,
            self.p if p is None else p,self.lock if lock is None else lock,CODEC,canonical,EVENTS)
    def changed(self,line,column,value):
        raw=list(self.raw);parts=raw[line].rstrip('\n').split(',');parts[column]=value;raw[line]=','.join(parts)+'\n';return raw
    def test_complete_waveform(self):
        r=self.audit();self.assertEqual(r['samples'],801);self.assertEqual(r['events']['lt_output'][0]['onset_tick'],600)
        self.assertFalse(r['native_execution_admitted_by_this_component'])
    def test_framed_complete(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);record=frame(path,''.join(self.raw))
            r=reader.audit_framed(path,record,self.w,self.p,self.lock,CODEC,canonical,EVENTS)
            self.assertTrue(r['artifact_verification']['verified'])
    def test_framed_tail_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);record=frame(path,''.join(self.raw));p=path/record['path'];p.write_bytes(p.read_bytes()+b'x')
            with self.assertRaises(ValueError):reader.audit_framed(path,record,self.w,self.p,self.lock,CODEC,canonical,EVENTS)
    def test_truncated_trace(self):
        with self.assertRaises(ValueError):self.audit(self.raw[:-1])
    def test_extra_trace(self):
        with self.assertRaises(ValueError):self.audit([*self.raw,self.raw[-1]])
    def test_duplicate_tick(self):
        with self.assertRaises(ValueError):self.audit([*self.raw[:5],self.raw[4],*self.raw[5:]])
    def test_changed_header(self):
        with self.assertRaises(ValueError):self.audit(['wrong\n',*self.raw[1:]])
    def test_partial_row(self):
        with self.assertRaises(ValueError):self.audit(self.changed(5,14,''))
    def test_nonfinite_analogue(self):
        with self.assertRaises(ValueError):self.audit(self.changed(5,9,'nan'))
    def test_nonbinary_source(self):
        with self.assertRaises(ValueError):self.audit(self.changed(21,2,'.25'))
    def test_wrong_absolute_clock(self):
        with self.assertRaises(ValueError):self.audit(self.changed(5,1,'7'))
    def test_nonzero_absolute_origin(self):
        w,p,lock,raw=fixture(origin=30001,neuron_ticks=(600,));self.assertEqual(self.audit(raw,w,p,lock)['samples'],801)
    def test_changed_declared_source_onset(self):
        self.w['expected_local_source_ticks'][0]+=1
        with self.assertRaises(ValueError):self.audit()
    def test_changed_reported_source_event(self):
        self.p['source_events'][0]['end_tick']+=1
        with self.assertRaises(ValueError):self.audit()
    def test_changed_source_width(self):
        with self.assertRaises(ValueError):self.audit(self.changed(41,2,'1'))
    def test_changed_typed_hash(self):
        self.p['tree_model_identity']['sha256']='0'*64
        with self.assertRaises(ValueError):self.audit()
    def test_changed_frozen_threshold(self):
        self.lock['threshold']=math.nextafter(.25,math.inf)
        with self.assertRaises(ValueError):self.audit()
    def test_changed_snapshot_after(self):
        self.p['receiver_model_identity_after']['diagnostics']=['changed']
        with self.assertRaises(ValueError):self.audit()
    def test_neuron_and_LT_stay_separate(self):
        w,p,lock,raw=fixture(neuron_ticks=(600,),lt_ticks=(700,));r=self.audit(raw,w,p,lock)
        self.assertFalse(r['lt_and_neuron_output_waveforms_equal']);self.assertEqual(r['events']['lt_output'][0]['onset_tick'],700)
    def test_terminal_censoring_retained(self):
        w,p,lock,raw=fixture(terminal_censored=True);self.assertEqual(self.audit(raw,w,p,lock)['terminal_right_censored'],[True,False,False,False])
    def test_whole_32_event_stream(self):
        ticks=tuple(20+40*i for i in range(32));w,p,lock,raw=fixture(ticks,end=1320)
        self.assertEqual(len(self.audit(raw,w,p,lock)['events']['source']),32)
    def test_maximum_planned_window_streamed(self):
        w,p,lock,raw=fixture(neuron_ticks=(600,));w.update(end_tick=527000,local_end_tick=527000,maximum_samples=527001)
        r=self.audit(lines(w,w['expected_local_source_ticks'],neuron_ticks=(600,)),w,p,lock)
        self.assertEqual(r['samples'],527001)
    def test_group_requires_every_window(self):
        group={'id':'g','windows':[self.w],'blocks':[]}
        with self.assertRaises(ValueError):reader.audit_group(group,[])
    def test_group_uses_LT_and_preserves_alternative_anchor(self):
        group={'id':'g','windows':[self.w],'blocks':[{'id':'b','window_id':self.w['id'],'role':'causal',
            'first_source_tick':20,'last_source_tick':500,'observed_response_begin_tick':500,
            'observed_response_end_tick':800,'response_right_censored':False,'original_target_end_tick':650}]}
        r=reader.audit_group(group,[self.audit()]);self.assertEqual(r['actual_event_count'],1)
        self.assertFalse(r['classification_accuracy_calculated']);self.assertEqual(r['original_target_anchor_counts'][0]['observed_event_count_after_original_end'],0)
    def test_P7_complete_request(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);record=frame(path,''.join(self.raw));isi=[.001,.004,.008,.012]
            self.p.update(threshold=.25,capture_complete=True,samples=801,reasons=[],stimulus={
                'source_isi_s':isi,'source_event_count':4,'path_count':4,'frequency_hz':20000,
                'end_tick':800,'maximum_samples':801,'pulse_width_s':.001,'amplitude':1.,
                'output_event_threshold':.5,'run_id':'fixture','trial_id':self.w['id'],'begin_s':0.,'end_s':.04})
            row={'id':self.w['id'],'window':self.w,'samples':801,'threshold':.25,'trace':record}
            r=reader.audit_window(path,row,self.p,self.lock,isi,CODEC,canonical,EVENTS,'fixture')
            self.assertTrue(r['artifact_verification']['verified'])
    def test_P7_changed_request_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d);record=frame(path,''.join(self.raw));isi=[.001,.004,.008,.012]
            self.p.update(threshold=.25,capture_complete=True,samples=801,reasons=[],stimulus={
                'source_isi_s':list(isi),'source_event_count':4,'path_count':4,'frequency_hz':20000,
                'end_tick':800,'maximum_samples':801,'pulse_width_s':.001,'amplitude':1.,
                'output_event_threshold':.5,'run_id':'fixture','trial_id':self.w['id'],'begin_s':0.,'end_s':.04})
            self.p['stimulus']['source_isi_s'][1]=math.nextafter(.004,math.inf)
            row={'id':self.w['id'],'window':self.w,'samples':801,'threshold':.25,'trace':record}
            with self.assertRaises(ValueError):reader.audit_window(path,row,self.p,self.lock,isi,CODEC,canonical,EVENTS,'fixture')


if __name__=='__main__':unittest.main(verbosity=2)
