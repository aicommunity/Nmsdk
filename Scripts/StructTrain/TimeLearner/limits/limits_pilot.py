"""Collect explicit development cases and precision scenarios before independent draws."""
import csv
import json
from math import comb,ceil,sqrt
from pathlib import Path
from statistics import stdev,mean
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.labelled_reader import design
from TimeLearner.packet_project_worker import sha,write


def power(n,plus,minus,alpha=.05/4):
    q = plus+minus
    p = plus/q
    result = 0.
    for k in range(1,n+1):
        pk = comb(n,k)*q**k*(1-q)**(n-k)
        tail = 0
        for i in range((k+1)//2):
            tail += comb(k,i)
            if 2*tail > alpha*2**k:
                break
            result += pk*comb(k,i)*(p**i*(1-p)**(k-i)+p**(k-i)*(1-p)**i)
    return result


def table(f):
    with open(f,encoding='utf-8-sig') as file:
        return list(csv.DictReader(file,delimiter=';'))


def pilot():
    # Selected, non-random applications only. Show discordant availability separately.
    a=table('stage34/models.csv')+table('Distal/distal.csv')+table('stage8/fit.csv')
    rows={r['source']:r for r in a}
    estimates=[]
    for group,names in [('nominal_exact',[('g4-A23','g3-D23'),('g4-A27','g4-D27'),
                       ('g4-A31','g3-D31'),('export2n4-A-exact','export2n11-D-exact')]),
                       ('nominal_tol',[('g4-A23T','g4-D23T'),('g4-A27T','g4-D27T'),
                       ('g4-A31T','g4-D31T'),('g4-A35T','g4-D35T'),('exportT-A-tolerant','exportT-D-tolerant')]),
                       ('first_contact',[('g4-A23T','g8-D23T'),('g4-A27T','g8-D27ctrl')]),
                       ('presentation',[('p8a-A23Ta1','p8a-D23Ta1'),('p8b-A27Ta1','p8b-D27Ta1'),
                                        ('p8a-A23Ea1','p8a-D23Ea1')])]:
        disp=[]
        discord=[]
        for x,y in names:
            r,s=rows[x],rows[y]
            success=[int(k.get('admitted',k.get('success'))) for k in (r,s)]
            discord.append(success[0]-success[1])
            if all(success):
                disp.append(float(r['false'])/int(r['negative'])-float(s['false'])/int(s['negative']))
        estimates.append(dict(cohort=group,pairs=names,admission=discord,grid_fpr=disp,
                              sd=stdev(disp) if len(disp)>1 else None))
    scenarios=[]
    for p,q in ((.5,0),(.4,.1),(.25,.05),(.15,.05)):
        scenarios.append(dict(plus=p,minus=q,power16=power(16,p,q),power20=power(20,p,q),
          n80=next((k for k in range(8,161) if power(k,p,q)>=.8),'>160')))
    times = {}
    for family,records in [('calculated',table('stage34/models.csv')+table('Distal/distal.csv')),
                           ('presented',table('stage8/fit.csv'))]:
        for m in 'AD':
            w=[float(r.get('wall_s',r.get('wall'))) for r in records if r.get('method','D')==m]
            times[family+m]=dict(n=len(w),mean=mean(w),maximum=max(w))
    return dict(observed=estimates,seconds=times,binary=scenarios,
                precision=[dict(sd=s,h16=1.96*s/4,n_h05=ceil((1.96*s/.05)**2)) for s in (.05,.10,.2,.3)])


def prior():
    cases={}
    def add(t,name):
        if len(t)==4 and t[-1]-t[0]==500:
            v=tuple(i-t[0]+20 for i in t)
            cases.setdefault(v,set()).add(name)
    for folder in ('study34','study5','tip/verification','read6','read7','read8'):
        for p in sorted(Path(folder).glob('*/job.json')):
            job=json.loads(p.read_bytes())
            if not isinstance(job.get('calibration'),dict) or job['calibration'].get('version') not in (2,3):
                continue
            for r in design(job)[0]:
                add(r['ticks'],str(p))
            if isinstance(job['inputs'],dict):
                for t in job['inputs']['windows']:
                    add(t,str(p))
    sources={}
    for folder in ('stage34','Distal','stage5','stage6','stage7','stage8'):
        for p in sorted(Path(folder).glob('*.csv')):
            sources[str(p)]=sha(p)
            for r in table(p):
                if r.get('t2') and r.get('t3'):
                    add([20,int(r['t2']),int(r['t3']),520],str(p))
                for field in ('ticks','target','inputs'):
                    if r.get(field):
                        add([int(i) for i in r[field].split()],str(p))
    return dict(tables=sources,rows=[[list(k),sorted(v)] for k,v in sorted(cases.items())])


if __name__=='__main__':
    data=prior()
    data['pilot']=pilot()
    write(Path(sys.argv[1]),data)
    print(len(data['rows']),data['pilot'])
