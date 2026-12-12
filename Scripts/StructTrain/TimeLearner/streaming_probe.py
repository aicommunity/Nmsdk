"""One-pass native trace checks with the existing peak and clock predicates."""
import math
import sys
from .native_evidence import after,equal,number,count,require,EvidenceError


class Plateaus:
    def __init__(self,minimum,emit):
        self.minimum,self.emit=minimum,emit
        self.left=self.value=None
        self.first=self.last=0
        self.begin=self.end=None

    def append(self,value,time,index):
        if self.value is None:
            self.value=value;self.first=self.last=index;self.begin=self.end=time
        elif value==self.value:
            self.last=index;self.end=time
        else:
            if (self.left is not None and self.value>=self.minimum and
                    self.value>self.left and self.value>value):
                self.emit(self.first,self.last,self.begin,self.end)
            self.left,self.value=self.value,value
            self.first=self.last=index;self.begin=self.end=time


class Window:
    def __init__(self,window,peak,minimum,assigned):
        self.channel=count(window['channel']);self.begin=number(window['begin']);self.end=number(window['end'])
        self.peak,self.assigned=peak,assigned
        self.count=self.candidates=0
        self.first=self.finish=None
        self.first_previous=self.finish_next=False
        self.last_included=None
        self.maximum=None;self.maximum_active=False
        self.maximum_first=self.maximum_last=0
        self.maximum_begin=self.maximum_end=None
        self.detector=Plateaus(minimum,self.found)

    def found(self,*args):
        self.candidates+=1

    def append(self,time,value,index):
        included=not after(self.begin,time) and not after(time,self.end)
        if self.finish is not None and index==self.finish+1:
            self.finish_next=included
        if not included:return
        if self.first is None and equal(time,self.peak['time']):
            self.first=index;self.first_previous=self.last_included==index-1
        if self.finish is None and equal(time,self.peak['plateau_end']):
            self.finish=index
        if not self.assigned:
            if self.maximum is None or value>self.maximum:
                self.maximum=value;self.maximum_first=self.maximum_last=self.count
                self.maximum_begin=self.maximum_end=time;self.maximum_active=True
            elif value==self.maximum and self.maximum_active:
                self.maximum_last=self.count;self.maximum_end=time
            else:self.maximum_active=False
            self.detector.append(value,time,self.count)
        self.last_included=index;self.count+=1

    def finish_check(self):
        require(self.count>=3,'incomplete_peak_window')
        if self.assigned:
            require(self.first is not None and self.finish is not None and self.first_previous and self.finish_next,
                    'clipped_assigned_wave')
        else:
            require(self.maximum_first>0 and self.maximum_last+1<self.count,'clipped_window_maximum')
            require(self.candidates==1,'ambiguous_isolated_peak_window')
            require(equal(self.maximum_begin,self.peak['time']) and equal(self.maximum_end,self.peak['plateau_end']),
                    'isolated_window_peak_mismatch')


def audit_rows(rows,spec,observation,assignments,windows,peaks,event_times,selection):
    baseline=[number(v) for v in spec['baseline']];width=len(baseline)+2
    rows=iter(rows)
    require(next(rows,None)==['time','stimulus']+[f'soma{i}' for i in range(len(baseline))],'unknown_trace_schema')
    begin,end=number(spec['begin']),number(spec['end']);gap=number(spec['maximum_sample_gap'])
    expected=count(observation['sample_count']);maximum=count(spec['maximum_samples'])
    require(expected>=3 and maximum>=expected,'sample_count_mismatch')
    require(gap>0,'invalid_sample_budget')
    roundoff=32*sys.float_info.epsilon*max(1.,abs(begin),abs(end))
    require(gap>2*roundoff,'insufficient_probe_timestamp_resolution')
    minimum=number(spec['minimum_amplitude'])
    requested={}
    def want(time,column):
        requested.setdefault(number(time),set()).add(column)
    for time in event_times:want(time,1)
    for channel,assignment in assignments.items():
        for wave in assignment['waves']:
            want(wave['time'],channel+2);want(wave['plateau_end'],channel+2)
    targets=sorted(requested);resolved={};next_target=0
    def resolve(time,previous,current):
        matches=[row for row in (previous,current) if row is not None and equal(row[0],time)]
        resolved[time]=(len(matches),{column:matches[0][column] for column in requested[time]} if len(matches)==1 else {})
    def at(time,column):
        matches,value=resolved[number(time)]
        require(matches==1,'timestamp_missing_or_ambiguous_in_trace')
        return value[column]
    seen={channel:0 for channel in assignments};disagrees={channel:False for channel in assignments}
    def found(channel,first,last,start,finish):
        ordinal=seen[channel];seen[channel]+=1
        if ordinal<len(assignments[channel]['waves']):
            wave=assignments[channel]['waves'][ordinal]
            if not (equal(wave['time'],start) and equal(wave['plateau_end'],finish)):
                disagrees[channel]=True
    detectors={channel:Plateaus(minimum,lambda *args,channel=channel:found(channel,*args)) for channel in assignments}
    regions=[Window(w,peaks[w['input_id']],minimum,selection=='assigned_burst_wave') for w in windows]
    first_two={channel:[] for channel in assignments};last_two={channel:[] for channel in assignments}
    previous=None;first_time=None;size=0;clock_bad=False
    for fields in rows:
        require(len(fields)==width,'ragged_trace')
        try:row=[float(v) for v in fields]
        except ValueError as error:raise EvidenceError('damaged_numeric_token') from error
        require(all(math.isfinite(v) for v in row),'nonfinite_trace')
        time=row[0]
        if previous is not None:
            if not (time>previous[0] and not after(time,previous[0]+gap)):
                clock_bad=True
        else:first_time=time
        while next_target<len(targets) and time>=targets[next_target]:
            resolve(targets[next_target],previous,row);next_target+=1
        values={channel:row[channel+2]-baseline[channel] for channel in assignments}
        for channel,detector in detectors.items():
            value=values[channel];detector.append(value,time,size)
            if len(first_two[channel])<2:first_two[channel].append(value)
            last_two[channel].append(value)
            if len(last_two[channel])>2:del last_two[channel][0]
        for region in regions:region.append(time,values[region.channel],size)
        previous=row;size+=1
    require(size==expected,'sample_count_mismatch')
    require(equal(first_time,begin) and equal(previous[0],end),'incomplete_trace_coverage')
    require(not clock_bad,'sample_gap_or_duplicate')
    while next_target<len(targets):
        resolve(targets[next_target],previous,None);next_target+=1
    for time in event_times:require(at(time,1)>0,'stimulus_timestamp_not_observed')
    for channel,assignment in assignments.items():
        start,finish=first_two[channel],last_two[channel]
        require(not (start[0]>=minimum and start[0]>=start[1]) and
                not (finish[-1]>=minimum and finish[-1]>=finish[-2]),'clipped_trace_wave')
        require(seen[channel]==len(assignment['waves']),'trace_wave_count_mismatch')
        require(not disagrees[channel],'wave_is_not_the_measured_trace_maximum')
        for wave in assignment['waves']:
            require(equal(at(wave['time'],channel+2),wave['raw_potential']),'raw_peak_trace_mismatch')
            require(equal(at(wave['plateau_end'],channel+2),wave['raw_potential']),'plateau_trace_mismatch')
    for region in regions:region.finish_check()
    return size
