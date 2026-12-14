"""Separate changes in the saved response, the active parameter and the manual computation order."""
from collections import Counter
import csv,sys
from campaign import table,root,Path
from order_controls import cases,versions,source,rows,target

def probes(folder):
    observations=[];changes=[]
    prefix='Model.NeuronTimeLearner.Neuron.'
    for case in cases:
        def extract(version):
            with (folder/version/case/'probe.tsv').open(encoding='utf-8',errors='replace') as f:
                items=[(r['stage'],r['component'][len(prefix):],r['property'],r['value']) for r in csv.DictReader(f,delimiter='\t')
                       if r['component'].startswith(prefix) and r['stage'] in ('loaded','reset','tick0')]
                fields={(s,c,p):v for s,c,p,v in items}
                assert len(fields)==len(items)
                return fields
        a,i,b=map(extract,versions)
        assert a.keys()==i.keys()==b.keys()
        for stage in ('loaded','reset','tick0'):
            at=[k for k in a if k[0]==stage]
            different=[k for k in at if not a[k]==i[k]==b[k]]
            for k in different:changes.append([case,*k,a[k],i[k],b[k]])
            observations.append([case,stage,len(at),sum(a[k]!=b[k] for k in at),sum(i[k]!=b[k] for k in at)])
    print(len(observations),len(changes),sum(r[2] for r in observations))
    table(target+'Stage-Changes','project stage component property start indexed final',changes)
    table(target+'Stage-Counts','project stage properties start_vs_final indexed_vs_final',observations)

def summary():
    totals=rows(root/(target+'Selectivity.csv'))
    data=rows(root/(target+'Paired.csv'))
    assert len(data)==184 and len(totals)==54
    first={r['project'] for r in totals if int(r['identical_rows'])!=8}
    assert {r['project'] for r in data}==set(cases)|first
    off,on=[source/x for x in cases[1:3]]
    assert (off/'Model_00.xml').read_bytes()==(on/'Model_00.xml').read_bytes()
    a,b=[(p/'Parameters_00.xml').read_bytes().splitlines() for p in (off,on)]
    assert len(a)==len(b)
    (u,v),=[(x,y) for x,y in zip(a,b) if x!=y]
    assert b'<UseAverageLTZonePotential ' in u and b'>0<' in u and u.replace(b'>0<',b'>1<')==v
    def response(name):return rows(source/name/'SelectivityLog/results.csv')
    assert response(cases[1])==response(cases[2])
    records=[]
    for r in totals:
        case=r['project']
        trial=[t for t in data if t['project']==case]
        if not trial:continue
        original=rows(source/case/'SelectivityLog/results.csv')
        assert len(trial)==len(original)==8
        assert [x['trial'] for x in original]==[x['trial'] for x in trial]
        n=sum(t['archive_equals_start']=='True' for t in trial)
        m=sum(t['start_equals_final']=='True' for t in trial)
        times=[round((float(x['final_time_s'])-float(x['start_time_s']))*1000,10) for x in trial
               if min(float(x['final_time_s']),float(x['start_time_s']))>=0.0]
        if m==8:
            effect='prior difference' if n<8 else 'control'
        elif all(x['changed_fields'] in ('','neuron_t_rel') for x in trial):
            effect='time only'
            assert n==8 and set(times)=={-.5} and len(times)==8-m
        else:
            assert case==cases[1] and n==8
            effect='averaging'
        counts=[sum(int(x[q+'_match']) for x in trial) for q in ['archive','start','final']]
        assert counts[0]==int(r['original_matches']) and counts[-1]==int(r['run_matches'])
        records.append([case,effect,n,m,*counts,len(times),min(times,default=''),max(times,default='')])
    print(Counter(r[1] for r in records))
    print(sum(t['archive_equals_start']=='True' for t in data),sum(t['start_equals_final']=='True' for t in data))
    print([sum(int(r[k]) for r in records) for k in (4,5,6)])
    table(target+'Effects','project effect archive_equals_start start_equals_final archive_matches start_matches final_matches joint_spikes min_shift_ms max_shift_ms',records)

if __name__=='__main__':
    if sys.argv[1]=='summary':summary()
    else:probes(Path(sys.argv[1]))
