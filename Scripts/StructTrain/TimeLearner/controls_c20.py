"""D330 and A271. Only training data from verified earlier archives."""
import json
import subprocess
from .controls_c19 import MANIFEST as EARLIER
from .packet_family_study import require, read, sha

MANIFEST=dict(EARLIER,
              C14R='748713e7dc09d5eeb0817b384829d8267be286ef3c8a03f054a8511542aa795e',
              C15='9459e257cdfae92dff8fc1e2c26a950c99fe682e3c5099972905971a94700ee3',
              S25='7db92b18ec09c49630e67515aedbfa5542741e5186e73aed9519d4b873d83cc1',
              S26='ae79ef7c88d980e1fab5bf66d8c77094ffa0c31e53ba4a40906bfa88e11c8449',
              C19='0e73decb85690c3d1956caee05451a43c27a09e519a9c4828f9c0069288f0f70')
FIRST=('S25-N','C16','C17','C18','C19')


def source(base,path):
    case,name=path.split('/',1)
    f=base/case
    require(sha(f/'manifest.json')==MANIFEST[case],'manifest '+case)
    require(sha(f/name)==read(f/'manifest.json')[name],'record '+path)
    return f/name


def dendrite(base):
    job=read(source(base,'C19/D-gap/D-gap-train.json'))
    require(job['train'] and not job['inputs'] and len(job['calibration'])==16,'training only')
    begin=source(base,'C19/tip.in').read_text().split()
    before,after=source(base,'C19/tip.txt').read_text().splitlines()
    require(list(map(int,begin[:4]))==job['target'] and before.split()[0]==begin[8],'tip input')
    rows=[['D',*begin,after.split()[0]],*job['calibration']]
    return ''.join(' '.join(map(str,row))+'\n' for row in rows)


def axons(base):
    lines=[]
    records={}
    for task in ('C14R','C15',*FIRST):
        folder='S25/'+task if task in ('C14R','C15','S25-N') else task
        other='S26/'+task if folder.startswith('S25/') else folder
        methods=[('A-S',folder),('A-RC',folder)]
        if folder.startswith('S25/') or task=='C16':methods.append(('A-if',other))
        if task in ('C16','C17','C18','C19'):
            methods.append(('A-sync','C16R' if task=='C16' else task))
        if task in ('C17','C18','C19'):
            methods.append(('A-joint','C17R' if task=='C17' else task))
        if task in ('S25-N','C16','C17','C18','C19'):methods.append(('A-full',folder))
        row={}
        for m,name in methods:
            a=read(source(base,name+'/'+m+'/training.json'))
            ok=not a['error']
            require(bool(a.get('released'))==ok and (not ok or a['windows']==51),'admission')
            ev=a['evidence']
            info=row[m]=dict(origin=name,admitted=ok,error=a['error'])
            if m in ('A-RC','A-full'):continue
            r=ev['request']
            require(r['synapse_ohms']==[86000000]*4,'nonuniform')
            if m=='A-S':center=r['center']
            require(r['center']==center,'different target')
            lines.append(['A',*center,*r['unit_links'],r['gain'],r['turn_on']])
            q=ev['stability']
            info.update(start=ev['first_edges'][0],links=r['unit_links'],high=q['high'],low=q['low'],
                        limiter=q['limiter'],initial=q['initial_high']-q['initial_low'])
        if task in ('C14R','C15'):
            old=read(source(base,task+'/reader/A-model.json'))['request']
            admission=read(source(base,task+'/reader/A-admission.json'))
            require(admission['released'] and old['center']==center and
                    old['delays']==row['A-if']['links'],'older full project')
            row['A-full']=dict(origin=task,admitted=True,error='',gain=old['gain'],turn_on=old['turn_on'])
        records[task]=dict(target=center,first=task in FIRST,methods=row)
    return ''.join(' '.join(map(str,r))+'\n' for r in lines),records


def assess(records,lines):
    it=iter(lines)
    for task,data in records.items():
        for m,r in data['methods'].items():
            if 'links' not in r:continue
            hi,lo,k,mask,*times=next(it).split()
            require(abs(float(hi)-r['high'])<1e-12 and abs(float(lo)-r['low'])<1e-12
                    and int(k)==r['limiter'] and list(map(int,times))==r['start'],'training '+task+m)
            r['collisions']=[j for j in range(1,8) if int(mask)&(1<<j)]
            r['gap']=float(hi)-float(lo)
        ms=data['methods']
        ref=ms['A-S']
        require(not ref['admitted'] or not ref['collisions'],'collision admitted')
        data['case']=('collision' if ref['collisions'] else
                      'separated' if ref['admitted'] else 'distinct but no separation')
    require(next(it,None) is None,'extra calculation')
    require(len({tuple(d['target']) for d in records.values()})==len(records),'duplicate targets')
    return [t for t in FIRST if records[t]['methods']['A-S']['admitted']]


def parse_d(text):
    rows=dict((r[0],r[1:]) for r in map(str.split,text.splitlines()))
    require(all(str(k) in rows for k in [*range(9),11,*range(12,29)]),'incomplete calibration')
    hi,low,k,gap=rows['train']
    top,bottom,limit,diff,ok=rows['with_calibration']
    high=float(hi)
    worst=max(range(13,29),key=lambda j:float(rows[str(j)][0]))
    cal=float(rows[str(worst)][0])
    require(top==hi and float(bottom)==max(cal,float(low)) and float(diff)==high-float(bottom)
            and bool(int(ok))==(float(diff)>8e-10),'bounds')
    return dict(high=high,training_gap=float(gap),limiter=int(k),calibration_max=cal,slot=worst-12,
                lower=float(bottom),combined_gap=float(diff),combined_limiter=int(limit),interval=bool(int(ok)))


def verify(folder,base,exe):
    a,records=axons(base)
    output={}
    for side,data in [('A',a),('D',dendrite(base))]:
        require(data==(folder/(side+'.in')).read_text(),'input identity')
        s=subprocess.check_output([exe/'check_c20_open'],input=data,text=True,timeout=240)
        require(s==(folder/(side+'.txt')).read_text(),'equation reconstruction')
        output[side]=s
    d=parse_d(output['D'])
    d['history']={}
    for trial,path in [('C16R','C17R/open/C16R-tip.txt'),('C17R','C17R/open/C17-tip.txt'),
                       ('C19','C19/tip.txt')]:
        v=list(map(float,source(base,path).read_text().splitlines()[1].split()))
        d['history'][trial]=dict(resistance=int(v[0]),gap=v[4],margin=v[6],initial=v[7])
    require(d['training_gap']==d['history']['C19']['gap'],'changed proposal')
    first=assess(records,output['A'].splitlines())
    probe=read(source(base,'S26/probes/results.json'))
    require(probe['A-nominal']['equal_starts'] and not probe['A-adjusted']['equal_starts']
            and records['C14R']['methods']['A-S']['collisions']
            and not records['C14R']['methods']['A-if']['collisions'],'C14R diagnostic')
    eq={}
    for trial in ('C16','S25-N'):
        data=source(base,'C17R/open/'+trial+'-A.ref').read_text().splitlines()
        _,lo,hi,k=data[0].split()
        eq[trial]=dict(gap=float(hi)-float(lo),links=list(map(int,data[2].split()[2:6])))
    return dict(D330=d,A271=dict(tasks=records,first_admissions=first,joint_equations_only=eq))
