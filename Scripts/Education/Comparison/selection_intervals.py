"""Compare consecutive intervals on the event trains used for the selection map."""
from itertools import combinations
import numpy as np
from campaign import table
from selection_frequency import trains, rows, check, unique


def measure(series):
    names = list(series)
    check(len(names)>=3,names)
    times = np.stack([series[k] for k in names])
    intervals = np.diff(times,axis=1)
    check(times.shape[1]>=2 and np.isfinite(times).all() and (intervals>0).all(),names)
    pairs = []
    for i,j in combinations(range(len(names)),2):
        delta = intervals[i]-intervals[j]
        offsets = times[i]-times[j]
        check(np.allclose(delta,np.diff(offsets),atol=1e-10,rtol=0),names)
        k = int(np.argmax(abs(delta)))
        pairs.append([names[i],names[j],len(delta),float(abs(delta[k])),k+1,
                      float(intervals[i,k]),float(intervals[j,k]),float(np.sqrt(np.mean(delta**2))),
                      float(offsets[0]),float(offsets[-1]),float(np.mean(delta))])
    return max(pairs,key=lambda p:p[3]),pairs,intervals


def generate():
    data = rows('Model-History/Selection.csv')
    freq = rows('Model-History/Frequency-Detail.csv')
    summary,detail,events = [],[],[]
    for r in data:
        if int(r['count'] or 0)<2:
            continue
        key = [r[k] for k in ('publication','group','case','series','Hz')]
        series = trains(r)
        top,pairs,intervals = measure(series)
        check(intervals.shape[1]+1==int(r['count']),key)
        check(top[3]<=2*float(r['max_event_ms'])+1e-7,key)
        summary.append(key+top)
        detail.extend(key+p for p in pairs)
        for (model,t),steps in zip(series.items(),intervals,strict=True):
            f = unique([x for x in freq if x['group']==r['group'] and x['case']==r['case']
                        and x['implementation']==model])
            check(abs(1000/np.mean(steps)-float(f['frequency_Hz']))<1e-9,(key,model))
            events.extend(key+[model,k+1,t[k],t[k+1],step] for k,step in enumerate(steps))
    check(len(summary)==78,len(summary))
    header = 'publication group case series cpp_Hz '
    fields = header+'left right intervals max_abs_ms index left_ms right_ms rms_ms first_offset_ms last_offset_ms mean_signed_ms'
    return [('Intervals',fields,summary),('Interval-Pairs',fields,detail),
            ('Interval-Trains',header+'implementation index start_ms next_ms interval_ms',events)]


if __name__=='__main__':
    for name,fields,data in generate():
        table('Model-History/'+name,fields,data)
        print(name,len(data))
