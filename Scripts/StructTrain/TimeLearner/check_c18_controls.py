"""Only earlier open examples. Verify D328 and A269 independently of C18."""
import json
from pathlib import Path
import subprocess
from .packet_family_study import require, read, sha
from .estimate_c18_pause import estimate, models
from .history_c17r import history
from .build_c17r_history import instrument

BINARY='8fa563a7461cd1957c9a478d8d4718ba7851099c6ff6a2c81257eea5bbb02d2a'
PARENTS={'C16R':'1fb9cafad863b6ade5594bdb8d53d0988b7d30ef42d1301dc9d26139c013c7b6',
         'C17R':'84db919bfa8f15f2c364ff27478dc13805c552fcd62ffc7036b3495aedde5a92'}


def interval(text):
    rows=[line.split() for line in text.splitlines()]
    states=[r for r in rows if r[0]=='state']
    result,=[r for r in rows if r[0]=='intersection']
    lo,hi=map(float,result[1:3])
    point=int(result[3])
    require(len(states)==2+int(bool(point)) and
            lo==max(float(s[3]) for s in states[:2]) and hi==min(float(s[4]) for s in states[:2])
            and (not point or lo<float(states[-1][2])<hi),'tangent interval')
    return dict(low=lo,high=hi,point=point,states=[list(map(float,r[1:])) for r in states])


def verify(folder,base,fit,exe):
    old=base/'C17R'
    for name in PARENTS:
        path=base/name
        require(sha(path/'manifest.json')==PARENTS[name],'old manifest')
        index=read(path/'manifest.json')
        files=['D-gap/training.json','D-gap/D-gap-train.json'] if name=='C16R' else [
            'open/C16R-tip.txt',*[m+'/training.json' for m in ['D-tip','A-joint']]]
        for file in files:require(sha(path/file)==index[file],'input provenance')
    b=json.loads(read(base/'C16R/D-gap/training.json')['model'])['request']
    resistance=(old/'open/C16R-tip.txt').read_text().splitlines()[1].split()[0]
    row=[b['site'],b['length'],b.get('middle_contacts',2),b['resistance'],b['shared_resistance'],
         b['middle_scale'],b['distal_scale'],resistance]
    j=read(base/'C16R/D-gap/D-gap-train.json')
    require(j['train'] and not j['inputs'] and j['target']==b['ticks'] and len(j['calibration'])==16,'training only')
    data=''.join(' '.join(map(str,v))+'\n' for v in [j['target'],row,*j['calibration']])
    require(data==(folder/'D.in').read_text(),'D328 data')
    value=subprocess.check_output([exe/'check_c18_interval'],input=data,text=True,timeout=240)
    require(value==(folder/'D.txt').read_text(),'D328 endpoint derivatives')
    spec=estimate(*models(old))
    require(spec==read(folder/'pause.json'),'interval changed')
    lead=spec['ticks']
    control=instrument((old/'fit/PacketController.cpp').read_text())
    require(control.replace('"history_ticks",100','"history_ticks",'+str(lead))
            .replace('? 100 : ticks','? '+str(lead)+' : ticks').replace('+100*offset','+'+str(lead)+'*offset')
            ==(folder/'HistoryController.cpp').read_text(),'diagnostic source')
    require((old/'fit/check_c17r_history.cpp').read_text().replace('lead=100','lead='+str(lead))
            ==(fit/'check_c18_pause.cpp').read_text(),'equation source')
    trials={}
    for m,node in [('D-tip',17),('A-joint',11)]:
        rows=history(old,m,exe/'check_c18_pause',folder=folder/'A269',pause=lead,binary=BINARY,node=node)
        trials[m]=dict(rows=rows,reset_gap=rows[0]['free_peak']-rows[1]['free_peak'],
                       after_gap=rows[2]['free_peak']-rows[3]['free_peak'],
                       common_gap=min(r['free_peak'] for r in rows[::2])-max(r['free_peak'] for r in rows[1::2]))
    return dict(D328=interval(value),A269=dict(spec=spec,trials=trials))
