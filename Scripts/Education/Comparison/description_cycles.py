"""Validate Qt description snapshots and saved project structures against originals."""
from check_descriptions import projects,verify,samples,report
from campaign import read,root,sys,Path,table
import csv,hashlib
from collections import Counter

def signature(folder):
    m=read(folder/'Model_00.xml').find('Model')
    edges=Counter((e.find('Item').text,e.find('Item').get('Name'),e.find('Item').get('Index'),
                   v.text,v.get('Name'),v.get('Index'))
                  for e in m.find('Links') for v in e.findall('Connector'))
    nodes={n.getroottree().getpath(n):n.get('Class') for n in m.iter() if n.get('Class')}
    coords={n.getroottree().getpath(n):tuple(map(float,n.text.split())) for n in m.iter('Coord')}
    curves=[v.text for v in read(folder/'Interface.xml').iter('SerieName')]
    assert edges and nodes and coords and curves,folder
    return edges,nodes,coords,curves

def audit(project,base):
    original=signature(project)
    result=[]
    for cycle in range(1,4):
        folder=base/str(cycle)/project.name
        info=verify(project,folder)
        current=signature(folder)
        for label,a,b in zip(['links','classes','coordinates','plots'],original,current):
            assert a==b,(project,cycle,label,len(a),len(b))
        text=(folder/'description.txt').read_bytes()
        result.append([info[0],cycle,sum(original[0].values()),len(original[1]),len(original[2]),
                       len(original[3]),info[3],info[4],hashlib.sha256(text).hexdigest()])
    assert len(set(r[-1] for r in result))==1,project
    return result,info+[3]

if __name__=='__main__':
    registry=root/'Project-Descriptions.csv'
    with registry.open(encoding='utf-8-sig') as f:
        previous={r['project']:r for r in csv.DictReader(f)}
    sources={}
    for path in map(Path,sys.argv[1:]):
        with (path/'Project-Descriptions.csv').open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                assert r['gui_saves']=='3' and r['project'] not in sources
                sources[r['project']]=path
    assert sources and sources.keys()<=previous.keys()
    details=[]
    checked={}
    for p in projects():
        name=p.relative_to(samples).as_posix()
        if name in sources:
            rows,info=audit(p,sources[name])
            assert previous[name]['sha256_lf']==info[4]
            details.extend(rows)
            checked[name]=info
        else:
            assert previous[name]['gui_saves']=='3'
            checked[name]=list(previous[name].values())
    assert checked.keys()==previous.keys()
    table('Description-Cycles','project cycle edges classes coords plots links markdown_sha256 rendered_text_sha256',details)
    report(registry,[checked[k] for k in previous])
    print(len(details),len(checked))
