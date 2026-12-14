"""Join measured results using a fixed protocol per group, never per-cell optimisation."""
from campaign import root, table
import csv
from collections import Counter
from itertools import combinations

base='Model-History/Matched-Cases'
ff='Results/N02-frequency/Grid64'
common=ff+'/Body/Common'
long='Results/N02-dendrites/Fine'
paper='Results/Table2022'
times=['matlab_native_ms','matlab_reference_ms','native_reference_ms']

def read(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return [dict(row,line=i) for i,row in enumerate(csv.DictReader(f),2)]

def check(ok,details):
    if not ok:
        raise ValueError(details)

def unique(rows):
    check(len(rows)==1,rows[:2])
    return rows[0]

def events(row,keys):
    n={int(row[k]) for k in keys}
    check(len(n)==1,row)
    count=n.pop()
    if not count:
        check(all(not row[k] for k in times),row)
        return count,None
    gaps=[float(row[k]) for k in times]
    check(all(0<=v<=.25 for v in gaps),row)
    return count,max(gaps)

def anchors():
    for r in read(base):
        g=r['group']
        if r['Hz']!=('128000' if g=='Pairs' else '32000'):
            continue
        if r['series'].endswith('_tol-0') or r['series'].startswith(('009-','010-','011-','101-')) or r['series']=='016-B_50_long-0':
            yield r

def table_case(cmp,measure,iaf):
    names=['MATLAB','Article']+(['IaFMidpoint'] if iaf else ['BioMidpoint','Bio2Midpoint'])
    def subset(rows):
        return [x for x in rows if x['Hz']=='32000' and x['profile']=='C2']
    values=[]
    for name in names:
        row=unique([x for x in subset(measure) if x['implementation']==name])
        seq=[float(t) for t in row['events_ms'].split(';') if t]
        check(len(seq)==int(row['count']),row)
        values.append(seq)
    check(len(set(map(len,values)))==1,values)
    gap=max((max(t)-min(t) for t in zip(*values)),default=None)
    pairs=[]
    for a,b in combinations(names,2):
        row=unique([x for x in subset(cmp) if {x['left'],x['right']}=={a,b}])
        check(row['response_pass']==row['waveform_pass']=='True',row)
        pairs.append(row)
    return len(values[0]),gap,max(float(x['maximum_au']) for x in pairs),pairs,' '.join(names[2:])

def generate():
    direct=read(common+'/Comparison')
    data={name:read(name) for name in (ff+'/Comparison',ff+'/Body/Comparison',long+'/Summary',
                                        paper+'/Comparison',paper+'/Measurements')}
    result=[]
    for r in anchors():
        g,c=r['group'],r['case']
        def match(path):
            return [x for x in data[path] if x['group']==g and x.get('case',x.get('cell'))==c]
        hz=int(r['Hz'])
        protocol=r['protocol']
        series=r['series']
        variant=r['native']
        curve=None
        detail=''
        lines=''
        if r['publication']=='2022':
            path=paper+'/Comparison'
            n,gap,curve,src,variant=table_case(match(path),match(paper+'/Measurements'),c=='IaF')
            series='C2'
            protocol='Experiments/Table2022.json'
        elif g in ('Electric','Pairs'):
            paired=g=='Pairs'
            hz=128000 if paired else 64000
            folder='Results/LinkedCurves/Grid/'
            protocol=folder+('Edges.json' if paired else 'Electric.json')
            path=folder+('Edges' if paired else 'Comparison')
            row=unique([x for x in read(path) if (x['group'],x['cell'],int(x['Hz']),x['e'])==(g,c,hz,'7')])
            n,gap=int(row['count']),float(row['event_ms'])
            curve=max(float(row[k]) for k in ('MP','MA','PA'))
            check(row['pass_curve']==row['pass_time']=='True' and float(row['frequency_pct'])<=1 and
                  curve==float(row['maximum_au']) and n==int(r['matlab_n']),row)
            if paired:
                variant='NSPNeuronBio + NPulseSynapseEdges + NPulseLTZoneProfile'
                r=dict(r,reference='N02PairTiming cuts (Article2022)')
            src=[row]
        elif g in ('PaceDepth','PaceSize','Y2021T200K2'):
            path='Results/BodySeries/Comparison'
            if g=='Y2021T200K2':
                series='016-B_50_long-0-tol9'
            else:
                hz=32000
                protocol='Results/BodySeries/Grid64/Pacemaker.json'
            row=unique([x for x in read(path) if (x['series'],x['group'],x['cell'],int(x['Hz']))==
                        (series,g,c,hz)])
            n,gap=int(row['count']),float(row['event_ms'])
            curve=max(float(row[k]) for k in ('MP','MA','PA'))
            check(row['pass_curve']==row['pass_time']=='True' and float(row['frequency_pct'])<=1 and
                  curve==float(row['maximum_au']) and n==int(r['matlab_n']),row)
            src=[row]
        elif g in ('SizeD0','SizeD1','SizeD2','SizeD3'):
            path='Results/Inertia/Body/Comparison'
            protocol='Results/Inertia/Body/Protocol.json'
            series=series.replace('-0','_tol-0')
            row=unique([x for x in read(path) if (x['series'],x['group'],x['cell'],int(x['Hz']))==
                        (series,g,c,hz)])
            n,gap=int(row['count']),float(row['event_ms'])
            curve=max(float(row[k]) for k in ('MP','MA','PA'))
            check(row['pass_curve']==row['pass_time']=='True' and float(row['frequency_pct'])<=1 and
                  curve==float(row['maximum_au']) and n==int(r['matlab_n']),row)
            src=[row]
        elif g=='FF50':
            path=common+'/Comparison'
            row=unique([x for x in direct if x['cell']==c and x['e']=='9'])
            check(row['pass']=='True' and float(row['frequency_pct'])<=1 and row['Hz']=='256000',row)
            src=[row]
            hz=int(row['Hz'])
            protocol=common+'/Grid.json'
            series='007-FFCharacteristic-e9'
            n,gap=int(row['count']),float(row['max_edge_ms'])
            curve=max(float(row[k]) for k in ('MP','MA','PA','cpp_all_ticks'))
        elif g.startswith('FF'):
            path=ff+'/Comparison'
            src=[unique([x for x in match(path) if x['e']=='7'])]
            check(src[0]['pass']=='True',src)
            n,gap=events(src[0],['matlab','native','reference'])
            hz=64000
            protocol=ff+'/Grid.json'
            detail=ff+'/Body/Comparison.csv'
            curves=[x for x in match(ff+'/Body/Comparison') if x['signal']=='body']
            check(len(curves)==3 and {frozenset([x['A'],x['B']]) for x in curves}==
                  {frozenset(pair) for pair in combinations(['Simulink','PulseLib','NArticleNeuron'],2)},curves)
            curve=max(float(x['maximum']) for x in curves)
            lines=' '.join(str(x['line']) for x in curves)
        elif g in ('ModGen','ModGenSyn'):
            hz=64000
            series=series[:4]+'A_fine-0'
            protocol=long+'/Grid.json'
            path=long+'/Summary'
            src=[unique([x for x in match(path) if x['mode']=='A_fine' and int(x['Hz'])==hz])]
            check(src[0]['peak_pass']==src[0]['curve_pass']=='True',src)
            curve=float(src[0]['maximum_au'])
            n=gap=None
        else:
            check(r['both']==r['all_three_025ms']=='True',r)
            n,gap=events(r,['matlab_n','native_n','reference_n'])
            path=base
            src=[r]
            if protocol in ('Experiments/Coupling.json','Experiments/Multistate.json','Experiments/Oscillation.json'):
                detail='Results/LinkedCurves/Comparison.csv'
                row=unique([x for x in read(detail[:-4]) if (x['series'],x['group'],x['cell'],int(x['Hz']))==
                            (series,g,c,hz)])
                curve=max(float(row[k]) for k in ('MP','MA','PA'))
                check(row['pass_curve']==str(curve<=.0005) and curve==float(row['maximum_au']),row)
                lines=str(row['line'])
            if r['publication']=='N01':
                detail='Results/N01-Nonlinear/Body/Comparison.csv'
                row=unique([x for x in read(detail[:-4]) if (x['group'],x['cell'],int(x['Hz']),x['signal'])==
                            (g,c,hz,'body')])
                curve=float(row['maximum_au'])
                check(row['pass_curve']==str(curve<=.0005) and n==int(row['spikes']),row)
                lines=str(row['line'])
            if r['publication']=='N03':
                detail='Results/Inertia/Summation/Comparison.csv'
                row=unique([x for x in read(detail[:-4]) if (x['series'],x['group'],x['cell'],int(x['Hz']))==
                            (series,g,c,hz)])
                curve=max(float(row[k]) for k in ('MP','MA','PA'))
                check(row['pass']=='True' and curve==float(row['maximum_au']),row)
                lines=str(row['line'])
        check(gap is not None or curve is not None,r)
        check(gap is None or 0<=gap<=.25,r)
        check(curve is None or 0<=curve<float('inf'),r)
        passed=None if curve is None else curve<=.0005
        check(passed is not False or gap is not None,r)
        check((root/protocol).is_file(),protocol)
        result.append([r['publication'],g,c,r['source_model'],r['matlab_cell'],variant,r['reference'],
                       hz,series,protocol,n,gap,curve,path+'.csv',' '.join(str(x['line']) for x in src),r['line'],detail,lines,passed])
    check(Counter(x[0] for x in result)==Counter(N01=11,N02=65,N03=6,**{'2015':2,'2022':36}),len(result))
    check({(x[1],x[2]) for x in result}=={(x['group'],x['case']) for x in read(base)},'case coverage')
    check(len({(x[1],x[2]) for x in result})==len(result),'duplicate')
    return result

if __name__=='__main__':
    rows=generate()
    table('Model-History/Selection','publication group case model cell native reference Hz series protocol count max_event_ms max_curve_au evidence rows anchor curve_table curve_rows curve_pass',rows)
    print(Counter(r[7] for r in rows))
    for k in (11,12):
        v=[r[k] for r in rows if r[k] is not None]
        print(len(v),max(v))
