"""Summarize measured trials without substituting predicted responses for data."""
from pathlib import Path
import csv,sys,xml.etree.ElementTree as ET
base,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
def write(name,header,rows):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf8') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)
def read(folder,file):
    with (folder/(file+'.csv')).open() as stream:
        return list(csv.reader(stream))
def counts(folder):
    tree=ET.parse(folder/'Model_00.xml')
    assert tree.findtext('.//IsNeedToTrain')=='0'
    lengths=list(map(int,tree.findtext('.//NumDendriteMembranePartsVec').split()))
    return [sum(c.tag.startswith('ExcSynapse') for c in tree.findall(f'.//Dendrite{i}_{n}/Components/*'))
            for i,n in enumerate(lengths,1)]
iterations,peaks,responses,decisions,score=[],[],[],[],[]
sensitivity=[]
ids=(22,72,122)
for mode in range(3):
    observed={}
    for train in ids:
        folder=base/f'{mode}-{train}-0'
        nc=counts(folder)
        trace=read(folder,'iterations')
        for row in trace:iterations.append([mode,train,*row])
        for i,count in enumerate(nc,1):
            values={int(n):(float(target),float(peak)) for _,k,n,target,peak,_ in trace if int(k)==i}
            if not values:
                assert i==5 and count==1
                continue
            target,peak=values[count]
            peaks.append([mode,train,i,count,target,peak,peak-target,abs(peak-target)])
        values=read(folder,'response')
        assert len(values)==35
        for row in values:
            key=int(row[0])
            if key<0:assert float(row[3-key])==0.
            responses.append([mode,train,*row])
            if key>0:observed.setdefault(key,[]).append((float(row[1]),int(row[2]),float(row[3])))
            else:sensitivity.append([mode,train,*row[:4]])
    assert sorted(observed)==list(range(1,151,5))
    for rule in ('first_spike','peak_sum'):
        hits=ties=silent=0
        for key,trials in sorted(observed.items()):
            assert len(trials)==3 and key not in ids
            truth=(key-1)//50+1
            if rule=='first_spike':
                scores={i:-first for i,(_,n,first) in enumerate(trials,1) if n}
            else:
                scores={i:peak for i,(peak,_,_) in enumerate(trials,1)}
            best=[i for i in scores if scores[i]==max(scores.values())]
            prediction=best[0] if len(best)==1 else 0
            hits+=int(prediction==truth)
            ties+=int(len(best)>1)
            silent+=int(not best)
            decisions.append([mode,rule,key,truth,prediction,len(best)])
        score.append([mode,rule,len(observed),hits,ties,silent,hits/len(observed)])
write('Iterations','mode trained_on seconds segment count target peak action',iterations)
write('Peaks','mode trained_on segment count target peak error absolute_error',peaks)
write('Responses','mode trained_on input peak_sum spikes first_s peak1 peak2 peak3 peak4 peak5',responses)
write('InputLoss','mode trained_on input peak_sum spikes first_s',sensitivity)
write('Predictions','mode rule input class prediction winners',decisions)
write('Iris','mode rule samples correct ties silent accuracy',score)
learner=base/'learner'
write('Learner','seconds segment count target peak action length_status previous_target_minus_peak',read(learner,'learner'))
print('Learner',counts(learner))
for row in score:print(*row)


# Plot signed errors against one common axis. Values are dimensionless.
scale=max(abs(row[-2]) for row in peaks)
step=0.0001
from math import ceil
limit=ceil(scale/step)
span=limit*step
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="930" height="540" viewBox="0 0 930 540">',
     '<rect width="930" height="540" fill="white"/>',
     '<g font-family="Arial, sans-serif" fill="#192d3b" font-size="15">',
     '<text x="24" y="33" font-size="22">Отклонение максимума потенциала от цели</text>',
     '<text x="24" y="61">Образец / сегмент</text>']
colors=['#2b6494','#a34512','#28775a']
for k,label in enumerate(['Историческое правило','Ближайшая амплитуда','Без превышения']):
    x=210+k*245
    svg.append(f'<rect x="{x}" y="48" width="16" height="12" fill="{colors[k]}"/><text x="{x+22}" y="60">{label}</text>')
for i in [-limit,-limit/2,0,limit/2,limit]:
    x=540+340*i/limit
    color='#5c6872' if i==0 else '#d3dae0'
    tick=f'{i*step:.5f}'.replace('.',',')
    svg.append(f'<path d="M{x} 78v402" stroke="{color}"/><text x="{x}" y="502" text-anchor="middle">{tick}</text>')
for j,train in enumerate(ids):
    for i in range(1,5):
        y=90+135*j+31*(i-1)
        svg.append(f'<text x="66" y="{y+7}">{train} / {i}</text>')
        for mode in range(3):
            error=next(row[-2] for row in peaks if row[:3]==[mode,train,i])
            dx=340*error/span
            svg.append(f'<rect x="{540+min(dx,0)}" y="{y-8+7*mode}" width="{abs(dx)}" height="6" fill="{colors[mode]}"/>')
svg.append('<text x="540" y="528" text-anchor="middle">A(n) − A₀, условные единицы</text></g></svg>')
(out/'Errors.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')
