"""A matched control packet can be copied only after every fit for that target was locked."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.search_allocate import manifest,BINARY,read,sha,write,require,code
from TimeLearner.limits.search_probe import validate


def authorize(data,root,digest,group,out):
    require(sha(root/'lock.json')==digest and manifest(root)==read(root/'lock.json')['files'] and
            read(root/'lock.json')['binary']==BINARY,'registration mismatch')
    design=read(root/'registration.json')
    require(len(group)==len(set(group)) and all(1<=n<=len(design['assignments']) for n in group),'indices')
    resolved={}
    for i in group:
        plan=design['assignments'][i-1]
        key=f'H{i:02}'
        cohort=[]
        for a,node in plan['nodes'].items():
            task,=[row for row in read(root/f'node{node}.json') if row[0]['name']==key and row[1]==a]
            s,arm,arms=task
            require(plan['arms'][a]==arms and s['nodes'][a]==node,'task list')
            for mode in arms:
                name=key+a+'-'+mode
                stamp=data/f'n{node}'/(name+'.frozen')
                d=read(stamp)
                require(d['target']==key and d['procedure']==a and d['arm']==mode,'wrong assignment')
                if d['state'] in ('blocked','blocked_scope'):
                    require(mode=='h_fixed' and d['base']==code(read(data/f'n{node}'/(key+a+'-h_base.frozen'))),
                            'wrong dependency')
                else:
                    require(d['binary']==BINARY and d['node']==node and d['state'] in (
                            'model','gap','timeout','packet_scope_requires_four',
                            'packet_first_contact_geometry','packet_first_contact_unavailable'),'unexpected failure')
                if d['state']=='model':
                    require(d['theta']>0 and d['windows']>0 and d['windows']%3==0 and
                            len(d['files'])==3 and len(d['graph'])==len(d['model'])==64,'incomplete model')
                cohort.append((node,name,task,sha(stamp),d))
        resolved[key]=cohort
    # Nothing from the sealed packets is used to select a fitted model.
    out.mkdir(mode=0o700)
    for node in sorted({record[0] for records in resolved.values() for record in records}):
        rows=[]
        released={}
        for items in resolved.values():
            for n,name,task,seal,d in items:
                if n!=node:
                    continue
                if task not in rows:
                    rows.append(task)
                if d['state']=='model':
                    packet=validate(task[0],task[1],read(root/'sealed'/(name+'.closed')))
                    released[name]=dict(seal=seal,packet=packet,identity=code(packet),graph=d['graph'])
        path=out/f'n{node}'
        path.mkdir()
        write(path/'tasks.json',rows)
        write(path/'release.json',released)
        print(node,sha(path/'tasks.json'),sha(path/'release.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('snapshots',type=Path)
    p.add_argument('root',type=Path)
    p.add_argument('digest')
    p.add_argument('out',type=Path)
    p.add_argument('group',type=int,nargs='+')
    a=p.parse_args()
    authorize(a.snapshots,a.root,a.digest,a.group,a.out)
