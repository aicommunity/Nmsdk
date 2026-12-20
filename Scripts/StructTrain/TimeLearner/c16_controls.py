"""Two bounded open controls, with no C16 inputs or optimisation."""
from pathlib import Path
import json
import subprocess
from .common_temporal_comparison import require
from .packet_project_worker import sha
from .packet_project_reader import read


def gather(out,parent):
    out.mkdir()
    for name,file in [('S26','C14R/D-R/training.json'),('S25','C14R/D-RC/training.json'),
                      ('C8R','reader/diagnosis.txt'),('C8R','audit.json')]:
        path=parent/name/file
        require(sha(path)==read(parent/name/'manifest.json')[file],'open archive')
        (out/(name+'-'+path.name)).write_bytes(path.read_bytes())


def assess(out,exe):
    prior=read(out/'S26-training.json')
    old=prior['evidence']['request']
    geo=read(out/'S25-training.json')['evidence']['request']
    require(prior['error']=='packet_training_gap' and old['length']==119 and geo['length']==115
            and all(old.get(k)==geo.get(k) for k in ('site','middle_contacts','ticks','tip'))
            and old['middle_scale']==old['distal_scale']==1,'different design')
    values=[*old['ticks'],old['site'],geo['length'],old.get('middle_contacts',2),
            old['resistance'],old['shared_resistance']]
    r=subprocess.check_output([exe],input=' '.join(map(str,values)),text=True).splitlines()
    rows=[list(map(float,x.split())) for x in r[:-1]]
    _,gap,i,hi,lo=r[-1].split()
    require(len(rows)==8 and abs(float(hi)-float(lo)-float(gap))<1e-14,'geometry result')
    data=(out/'C8R-diagnosis.txt').read_text().splitlines()
    require(read(out/'C8R-audit.json')['A']['admitted'] is False
            and data[-1]=='unstable training response','wrong failure')
    group=[list(map(float,x.split())) for x in data[3:-1]]
    require(len(group)==8 and all(x[2:6]!=group[0][2:6] for x in group[1:]),'C8R collision')
    worst=max(group[1:],key=lambda x:x[-1])
    require(worst[-1]>group[0][-1] and worst[:2]==[333,376],'C8R gap')
    return dict(D324=dict(original=prior['pair'],rows=rows,gap=float(gap),limiter=int(i),
                          high=float(hi),low=float(lo),length=115),
                A265=dict(target=group[0],limiter=worst,gap=group[0][-1]-worst[-1],
                          distinct_controls=len(group)-1,stage='C8R after stem correction'))
