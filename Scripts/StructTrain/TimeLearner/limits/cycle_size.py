"""Pre-enrolment sensitivity. Whole target is the unit, not a row of the grid."""
import csv
from math import comb,ceil,fsum
from pathlib import Path
import sys
import statistics
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.common_temporal_comparison import require


def pmf(n,p):
    return [comb(n,k)*(p**k)*((1-p)**(n-k)) for k in range(n+1)]


def power(n,plus,minus,alpha):
    # Condition on m discordant targets, then on direction of discordance.
    value=0.
    for m,pr in enumerate(pmf(n,plus+minus)):
        if not pr:
            continue
        cumulative=0.
        lower=-1
        for k in range(m//2+1):
            cumulative+=comb(m,k)*(.5**m)
            if 2*cumulative>alpha:
                break
            lower=k
        if lower<0:
            continue
        q=pmf(m,plus/(plus+minus))
        value+=pr*(sum(q[:lower+1])+sum(q[m-lower:]))
    return value


def estimate(path,sample,output):
    with path.open(encoding='utf-8-sig') as file:
        data=list(csv.DictReader(file,delimiter=';'))
    require(len(data)==160,'incomplete baseline')
    with sample.open(encoding='utf-8-sig') as file:
        pilot=list(csv.DictReader(file,delimiter=';'))
    require(len(pilot)==32,'incomplete paired pilot')
    result=[]
    for arm in ['AT3','DT3','AT2','DT2','AE3','DE3','AE2','DE2']:
        rows=[r for r in data if r['source'].endswith(arm)]
        ready=[r for r in rows if r['model']]
        require(len(rows)==20,'arm')
        value=lambda key:statistics.mean(float(x[key]) for x in rows)
        result.append(dict(arm=arm,assigned=len(rows),ready=len(ready),usable_rate=len(ready)/len(rows),
                           solved=sum(int(r['solved']) for r in rows),mean_cpu=value('train_seconds_cpu'),
                           mean_wall=value('train_seconds_wall')))
    detail=[]
    for i in [8,12,16,20,32,64,96,128,160]:
        for win,loss in [(.2,0),(.25,.05),(.3,.1),(.4,0),(.5,0),(.6,0),(.7,0),(.8,0)]:
            detail.append(dict(n=i,win=win,loss=loss,power=round(power(i,win,loss,.05),12),
                               power_first_holm=round(power(i,win,loss,.0125),12)))
    costs=[]
    for arm in ['DT2','DT3','AT2','AT3']:
        rows=[r for r in pilot if r['case'].endswith(arm)]
        spend=fsum(float(r['cpu']) for r in rows if r['arm'] in ['fixed20','joint20','structure40'])
        rates=next(r for r in result if r['arm']==arm)
        costs.append(dict(arm=arm,three_additional_trials=spend,expected_full_fit_cpu=
                 rates['mean_cpu']+rates['usable_rate']*spend))
    output.mkdir()
    table(output/'baseline.csv',result)
    table(output/'sensitivity.csv',detail)
    table(output/'cost.csv',costs)
    table(output/'precision.csv',[dict(sd=s,half=h,required=ceil((1.96*s/h)**2))
                                   for s in [.05,.1,.2] for h in [.025,.05,.1]])
    for r in result:
        print(r['arm'],r['ready'],r['solved'])
    for row in detail:
        if row['n'] in (12,16,20,64,128) and row['win'] in (.2,.25,.6,.8):
            print(row['n'],row['win'],round(row['power_first_holm'],3))


if __name__=='__main__':
    estimate(*map(Path,sys.argv[1:]))
