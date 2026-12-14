"""Read every scientific P8 dense scalar, retaining negative physical outcomes.

No model execution. A closed per-window QCF is checked in full; source, terminal,
neuron and LT-zone events are reconstructed separately. Optional native frames
are compared at every tick. A projected training CSV is a lossless reader input,
never a substitute for the complete all-recipient primary QCF.
"""
import csv
import math
from pathlib import Path
import re

from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import close


def need(condition,reason):
    if not condition:raise ValueError('p8_scientific_dense_'+reason)


def number(value):
    need(type(value) in (int,float) and math.isfinite(value),'finite_number');return float(value)


class Events:
    def __init__(self):self.current=None;self.events=[]
    def observe(self,tick,value):
        high=value>.5
        if high:
            if self.current is None:self.current=dict(onset_tick=tick,end_tick=tick,peak=value,right_censored=False)
            else:self.current['peak']=max(self.current['peak'],value)
        elif self.current is not None:
            self.current['end_tick']=tick;self.events.append(self.current);self.current=None
    def finish(self,samples):
        if self.current is not None:
            self.current.update(end_tick=samples,right_censored=True);self.events.append(self.current);self.current=None
        return self.events


def same_events(actual,expected):
    need(type(expected) is list and len(actual)==len(expected),'event_count')
    for own,saved in zip(actual,expected):
        need(set(saved)=={'onset_tick','end_tick','peak','right_censored'} and
            own['onset_tick']==saved['onset_tick'] and own['end_tick']==saved['end_tick'] and
            own['right_censored'] is saved['right_censored'] and close(own['peak'],number(saved['peak'])),'event_values')


def read_window(root,reference,receiver_ids,source_ticks,*,end_tick=30000,frequency=20000,
                native_frames=None,projection=None,actor_id=None):
    need(type(receiver_ids) is list and 1<=len(receiver_ids)<=16 and len(set(receiver_ids))==len(receiver_ids) and
        all(type(r) is str and re.fullmatch('[A-Za-z0-9_]+',r) for r in receiver_ids),'receiver_roster')
    need(type(end_tick) is int and end_tick==30000 and frequency==20000 and
        type(source_ticks) is list and len(source_ticks)==4 and all(type(v) is int and 0<v<=end_tick for v in source_ticks) and
        source_ticks==sorted(set(source_ticks)),'M4_declared_clock_and_source')
    need(type(reference) is dict and reference['samples']==end_tick+1 and 'dense' in reference,'closed_window_reference')
    if native_frames is not None:
        need(type(native_frames) is list and len(native_frames)==len(receiver_ids) and
            all(type(rows) is list and len(rows)==end_tick+1 for rows in native_frames),'all_native_frames')
    need((projection is None and actor_id is None) or (projection is not None and actor_id in receiver_ids),'projection_actor')
    header=['tick','time','source']
    for rid in receiver_ids:
        header += [rid+'_terminal'+str(i) for i in range(4)]+[rid+'_soma'+str(i) for i in range(4)]
        header += [rid+'_lt_input',rid+'_output',rid+'_lt_output',rid+'_lt_potential']
    record=reference['dense'];path=Path(root)/record['path'];reader=FramedArtifactReader(path,record)
    rows=csv.reader(reader.lines());need(next(rows,None)==header,'exact_header')
    source_events=Events();terminals=[[Events() for _ in range(4)] for _ in receiver_ids]
    neurons=[Events() for _ in receiver_ids];zone_outputs=[Events() for _ in receiver_ids]
    ranges=[dict(lt_input_min=math.inf,lt_input_max=-math.inf,lt_potential_min=math.inf,lt_potential_max=-math.inf) for _ in receiver_ids]
    first_time=None;last_time=None;samples=0;stream=None;writer=None
    try:
        if projection is not None:
            stream=Path(projection).open('x',encoding='utf-8',newline='');writer=csv.writer(stream,lineterminator='\n')
            writer.writerow(['time','stimulus']+['soma'+str(i) for i in range(4)])
        for cells in rows:
            need(samples<=end_tick and len(cells)==len(header),'row_shape_or_extra_tick')
            values=[float(v) for v in cells];need(all(math.isfinite(v) for v in values),'nonfinite_scalar')
            tick=samples;need(values[0]==tick and values[2] in (0.,1.),'tick_or_ordinary_source')
            if first_time is None:first_time=values[1];need(first_time>=0,'nonnegative_clock')
            need(close(values[1],first_time+tick/frequency) and (last_time is None or values[1]>last_time),'complete_clock')
            source_events.observe(tick,values[2])
            for n,rid in enumerate(receiver_ids):
                base=3+12*n
                for i in range(4):terminals[n][i].observe(tick,values[base+i])
                neurons[n].observe(tick,values[base+9]);zone_outputs[n].observe(tick,values[base+10])
                limits=ranges[n]
                for key,column in (('lt_input',base+8),('lt_potential',base+11)):
                    limits[key+'_min']=min(limits[key+'_min'],values[column]);limits[key+'_max']=max(limits[key+'_max'],values[column])
                if native_frames is not None:
                    frame=native_frames[n][tick]
                    need(close(number(frame['time']),values[1]) and number(frame['stimulus'])==values[2] and
                        len(frame['soma'])==4 and all(close(number(a),b) for a,b in zip(frame['soma'],values[base+4:base+8])) and
                        close(number(frame['lt_output']),values[base+10]) and close(number(frame['lt_potential']),values[base+11]),'native_frame_scalar_disagreement')
                if writer is not None and rid==actor_id:writer.writerow([cells[1],cells[2],*cells[base+4:base+8]])
            samples+=1;last_time=values[1]
        need(samples==end_tick+1,'missing_ticks');verification=reader.verification()
        source=source_events.finish(samples)
        need(source and [v['onset_tick'] for v in source]==source_ticks and not source[-1]['right_censored'],'actual_M4_source_onsets')
    finally:
        if stream is not None:stream.close()
    return dict(complete=True,samples=samples,scalars=samples*len(header),begin=first_time,end=last_time,source_events=source,
        receivers=[dict(receiver_id=rid,terminal_events=[v.finish(samples) for v in terminals[n]],neuron_events=neurons[n].finish(samples),
            lt_zone_output_events=zone_outputs[n].finish(samples),**ranges[n]) for n,rid in enumerate(receiver_ids)],
        framed_verification=verification,every_dense_scalar_read=True,every_native_frame_compared=native_frames is not None,
        potential_units='arbitrary_model_units',classification_evaluated=False,model_executed_by_reader=False,full_P8_accepted=False)
