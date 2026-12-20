"""C21R. Audit D333 and D334 on open inputs and the single D-early native retry."""
import json
import subprocess
import sys
from pathlib import Path
from .compare_c16r import changed
from .compare_c17 import replay, check_prediction
from .compare_packet_families import native
from .compare_packet_restricted import table
from .compare_c21 import output
from .compare_c18 import axon
from .predict_c21r import METHOD, DESIGN, PANEL, forecast
from .packet_family_study import require, read, sealed, sha, digest


def controls(root,tmp,d,prev):
    folder=root/'open'
    def run(tool,source,result,*args):
        data=(folder/source).read_text()
        text=subprocess.check_output([tmp/tool,*args],input=data,text=True,timeout=240)
        require(text==(folder/result).read_text(),'control '+result)
        return [s.split() for s in text.splitlines()]
    targets=[list(map(int,t.split())) for t in (folder/'D333.in').read_text().splitlines()]
    require(len(targets)==6 and targets[-1]==list(d.target.ticks) and targets[-2]==
            list(map(int,(folder/'D.in').read_text().split())) and
            list(map(int,(folder/'C21.in').read_text().split()))==targets[-1] and
            [list(map(int,t.split())) for t in (folder/'D333-cal.in').read_text().splitlines()]
            ==[list(p.ticks) for p in d.calibration],'training input')
    trace=run('diagnose_c21','C21.in','paths.txt')
    steps=[s[2:] for s in trace if s[:2]==['step','0']]
    require(len(steps)==14 and steps==[s[2:] for s in trace if s[:2]==['step','1']],
            'D-pair path')
    table(steps,tmp/'steps.csv',
          'step site length limiting target_tick limiting_tick isolated_offset gap x0 x1 x2'.split()+
          ['gap_'+str(i) for i in range(len(steps[0])-11)])
    check=run('check_d333','D333.in','D333.txt')
    require([s[3] for s in check if s[0]=='study']==list('000011'),'D333 transfer')
    full=run('check_d333','D333-cal.in','D333-cal.txt','calibration')
    require(check[-2:]==full[:2] and full[-1]==['level',read(root/'prediction.json')[METHOD]['accepted']],
            'D333 calibration')
    ablations,parts=[],{}
    for t,name in [('D','C20'),('C21','C21')]:
        obs=run('check_d332',t+'.in',t+'.ablation','ablate')
        for s in obs[:4]:
            ablations.append([name,*s])
        a,b=[list(map(float,x[4:])) for x in obs if x[0]=='parts']
        v=[x-y for x,y in zip(a,b)]
        require(len(v)==3 and abs(sum(v)-float(obs[0][3]))<1e-12,'component sum')
        parts[name]=v
        if name=='C21':
            q=prev['results']['D-S']
            geometry=q['request']
            require(abs(q['pair']['gap']-float(obs[2][3]))<1e-12 and
                    [geometry['site'],geometry['length'],geometry['middle_contacts']]==
                    list(map(int,full[1][1:4])),'structural control')
    table(ablations,tmp/'ablation.csv',
          'task condition offset amplitude_error gap margin limiting middle distal resistance shared'.split())
    return parts


def compare(root,tmp):
    c,d,_=sealed(root)
    parent=root.parent/'C21'
    proto=read(root/'protocol.json')
    cfg=read(root/'experiment.json')
    for f,h in proto['reader'].items():
        require(sha(Path(__file__).parent/f)==h,'reader '+f)
    for f,h in read(parent/'manifest.json').items():
        require(sha(parent/f)==h,'C21 file '+f)
    prev=read(parent/'summary.json')
    pred=forecast(parent,tmp/'check_c21_fit')
    require(proto['known_target'] and cfg['binary']==proto['binary'] and cfg['methods']==[METHOD]
            and proto['parent']==sha(parent/'experiment.json') and
            proto['forecast']==sha(root/'prediction.json') and read(root/'prediction.json')==pred and
            all(cfg[k]==proto[k]==c[k]==prev[k]==ref for k,ref in [('design',DESIGN),('sealed',PANEL)]),
            'same C21 inputs and declaration')
    records,results,free={},{},{}
    for m in prev['results']:
        if m.startswith('D-'):
            require(proto['failed'][m]==sha(parent/m/'training.json') and
                    'released' not in read(parent/m/'training.json'),'previous admission')
        r,rows=native(parent,m)
        if rows:
            axon(parent,tmp,m,r,rows,d)
            if m=='A-route':r['timing']['measured_test']=True
        require(all(digest(v)==digest(prev['results'][m][k]) for k,v in r.items()),'C21 '+m)
        if rows:require([v['ticks'] for v in rows]==[x.ticks for x in d.test],'comparison inputs')
        results[m]=prev['results'][m]
        records[m]=rows
    parts=controls(root,tmp,d,prev)
    r,rows=native(root,METHOD)
    check_prediction(pred[METHOD],r)
    r['admitted']=bool(rows)
    records[METHOD]=rows
    results[METHOD]=r
    diff=None
    if rows:
        require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'different panel')
        free[METHOD]=replay(root,tmp,METHOD,r,rows)
        diff=changed(rows,records['A-route'])
    series=dict.fromkeys(prev['results'],'C21')
    series[METHOD]='C21R'
    output(tmp,series,results,records,free,records['A-S'])
    return dict(known_target=True,target=d.target.ticks,design=DESIGN,sealed=PANEL,
                source=series,results=results,contributions=parts,changes_D_to_A=diff)


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
