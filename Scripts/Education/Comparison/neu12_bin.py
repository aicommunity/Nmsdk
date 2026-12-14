"""Static 2012 Bin evidence. Read Git objects only, without executing archived projects."""
import csv, subprocess, sys, re
from collections import defaultdict, deque
from pathlib import Path
from lxml import etree as xml

out=Path('Docs/Audit/Neuron-Models-Comparison/Results/NEU12/Bin2012')
def table(name,head,rows):
    out.mkdir(exist_ok=True,parents=True)
    with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([head.split(),*rows])

def scan(repo):
    def git(*args):
        return subprocess.check_output(['git','-C',repo,'--no-lazy-fetch',*args])
    cache={}
    def read(blob):
        if not blob:return None
        if blob not in cache:
            b=raw.pop(blob)
            # Old unsigned byte serializer. Preserve original objects on disk.
            b=re.sub(rb'(<(?:ComPort|ServoNumber) [^<>]*>)([\x01-\x08\x0b\x0c\x0e-\x1f])(?=</)',lambda m:m[1]+str(m[2][0]).encode(),b)
            cache[blob]=xml.fromstring(b,xml.XMLParser(encoding='windows-1251',resolve_entities=False))
        return cache[blob]
    history=sorted(x.split() for x in git('log','--all','--format=%cI %H').decode().splitlines() if x.startswith('2012-'))
    versions={};refs=[];cases=[];links=[];cells=[];plants=[];pairs=[];structure=[]
    for date,rev in history:
        files={x.split('\t')[1]:x.split()[2] for x in git('ls-tree','-r',rev).decode().splitlines()}
        for name,blob in sorted(files.items()):
            if not name.lower().endswith('.xml') or '/' not in name:continue
            folder,leaf=name.rsplit('/',1)
            if leaf.lower().startswith(('interface','param','state')):continue
            param=next((v for k,v in files.items() if k.lower()==folder.lower()+'/parameters.xml'),'')
            key=(name,blob,param)
            if key not in versions:versions[key]=len(versions)+1
            ini=next((v for k,v in files.items() if k.lower()==folder.lower()+'/project.ini'),'')
            refs.append([date,rev,versions[key],name,blob,param,ini])
    ids=sorted({b for _,m,p in versions for b in (m,p) if b})
    batch=subprocess.Popen(['git','-C',repo,'--no-lazy-fetch','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    import io
    buf=io.BytesIO(batch.communicate(('\n'.join(ids)+'\n').encode())[0])
    assert batch.returncode==0
    raw={}
    for b in ids:
        header=buf.readline().decode().split()
        assert header[:2]==[b,'blob'],header
        raw[b]=buf.read(int(header[2]))
        assert buf.read(1)==b'\n'
    for ini in {x[-1] for x in refs if x[3].startswith('NeuronTimeConstnantsTest/')}:
        t=git('cat-file','blob',ini)
        for tag,v in [('DefaultTimeStep','2000'),('GlobalTimeStep','2000'),('ParametersFileName','Parameters.xml'),('ModelFileName','model.xml')]:
            assert ('<'+tag+'>'+v+'</'+tag+'>').encode() in t
    for (name,blob,param),idx in versions.items():
        doc=read(blob)
        model=doc.find('Model')
        if model is None:raise ValueError((name,doc.tag))
        overlay=read(param).find('Model') if param else None
        def value(path,key):
            for src in [overlay,model]:
                if src is None:continue
                node=src.find('Components/'+path.replace('.','/Components/')+'/Parameters/'+key)
                if node is not None:return ' '.join(' '.join(node.itertext()).split())
            return ''
        classes={}
        def descend(node,prefix=''):
            for c in node.findall('Components/*'):
                classes[prefix+c.tag]=c.get('Class','')
                descend(c,prefix+c.tag+'.')
        descend(model)
        edges=[]
        for e in model.findall('Links/elem'):
            a=e.find('Item')
            for b in e.findall('Connector'):
                edges.append((a.text,b.text))
                links.append([idx,a.text,a.get('Index'),b.text,b.get('Index')])
        def paths(cls):return [k for k,v in classes.items() if v==cls]
        engines=paths('NDCEngine')
        pac=paths('NPac')
        aff=[k for k,v in classes.items() if 'AfferentNeuron' in v]
        moto=[k for k in classes if re.fullmatch(r'Motoneuron\d*',k.split('.')[-1])]
        for k in sorted(set(moto+[n for n in classes if classes[n] in ('NNewSynSPNeuron','NSynSPNeuron','NSynMotoneuron','NNewSynMotoneuron')])):
            sections={n for n in classes if n.rsplit('.',1)[0]==k and 'Membrane' in classes[n]}
            channels={n:n.rsplit('.',1)[0] for n in classes if n.rsplit('.',1)[0] in sections and 'Channel' in classes[n]}
            inter={(channels[a],channels[b]) for a,b in edges if a in channels and b in channels and channels[a]!=channels[b]}
            reciprocal=sum((b,a) in inter for a,b in inter)//2
            caps=sorted(set(value(n,'Capacity') for n in channels))
            structure.append([idx,k,classes[k],int(k in moto),len(sections),len(channels),
                              ' '.join(caps),len(inter),reciprocal,
                              ' '.join(sorted(a.split('.')[-1]+'>'+b.split('.')[-1] for a,b in inter))])
        def owner(n):
            return next((k for k in aff+moto if n==k or n.startswith(k+'.')),n)
        graph=defaultdict(set)
        for a,b in edges:
            if a and b:graph[owner(a)].add(owner(b))
        def route(start):
            q=deque([(start,0,[start])]);seen=set()
            while q:
                n,i,steps=q.popleft()
                if (n,i) in seen:continue
                seen.add((n,i))
                if i==4:return ' > '.join(steps)
                for x in sorted(graph[n]):
                    if x==start and i!=3:continue
                    q.append((x,i+int(x in [aff,moto,pac,[start]][i]),steps+[x]))
            return ''
        routes=[route(k) for k in engines]
        cases.append([idx,name,len(edges),len(engines),len(aff),len(moto),len(pac),
                      ' '.join(sorted(set(classes[k] for k in moto))),
                      ' '.join(k for k in classes if 'multistate' in (k+classes[k]).lower()),' | '.join(filter(None,routes))])
        for k in engines+pac:
            plants.append([idx,k,classes[k],*[value(k,p) for p in fields]])
        if 'neurontimeconst' in name.lower():
            for cell in ['SPNeuron','Motoneuron']:
                def normalized(c):
                    def label(n):
                        return '$' + n[len(c):] if n==c or n.startswith(c+'.') else n
                    return sorted((label(a),po,label(b),pi) for j,a,po,b,pi in local
                                  if owner_cell(a,c) or owner_cell(b,c))
                def owner_cell(n,c):return n==c or n.startswith(c+'.')
                local=[row for row in links if row[0]==idx]
                def props(c):
                    n=overlay.find('Components/'+c)
                    return {x.getroottree().getpath(x).split('/',5)[-1]:x.text for x in n.iter()
                            if len(x)==0 and x.tag!='Coord'}
                a,b=props(cell),props(cell+'2')
                diff=sorted(k for k in set(a)|set(b) if a.get(k)!=b.get(k))
                assert diff and all(k.endswith('/Capacity') and float(a[k])==1e-9 and float(b[k])==1e-7 for k in diff)
                left,right=normalized(cell),normalized(cell+'2')
                assert [(a,b,c) for a,b,c,d in left]==[(a,b,c) for a,b,c,d in right]
                changed=[(a,b,c,d,h) for (a,b,c,d),(_,_,_,h) in zip(left,right) if d!=h]
                if cell=='SPNeuron':
                    assert changed==[('PGenerator','0','$.PNeuronMembrane.PosChannel','1','2')]
                else:assert not changed
                pairs.append([idx,cell,classes[cell],classes[cell+'2'],len(a),len(diff),
                              normalized(cell)==normalized(cell+'2'),' '.join(diff)])
            for n in model.findall('Components/*'):
                if n.get('Class')=='NPGenerator':continue
                for k in classes:
                    if not k.startswith(n.tag+'.') or not value(k,'Capacity'):continue
                    r,c=value(k,'Resistance'),value(k,'Capacity')
                    cells.append([idx,n.tag,n.get('Class'),k,r,c,format(float(r)*float(c),'.12g'),
                                  value('PGenerator','Frequency'),value('PGenerator','PulseLength'),*[value(k,p) for p in channel_fields]])
    print(len(history),len(refs),len(versions),len(cache),len(cells),sum(bool(x[-1]) for x in cases))
    table('Structure','id cell class motor sections channels capacities_F inter_section_edges reciprocal_pairs directions',structure)
    table('Pairs','id pair first_class second_class leaves_without_coord capacity_changes same_links changed_paths',pairs)
    table('Snapshots','date revision id model model_blob parameters_blob project_ini_blob',refs)
    table('Circuits','id model links engines afferents motoneurons pac motor_classes multistate_name component_route',cases)
    table('Links','id source port_out destination port_in',links)
    table('Components','id path class '+' '.join(fields),plants)
    table('Membrane','id cell class channel R_ohm C_F RC_s generator_Frequency pulse_s '+' '.join(channel_fields),cells)

channel_fields='SecretionTC DissociationTC FBResistance SynapseResistance InhibitionCoeff'.split()
fields='Activity Resistance Inductance Tm EMFactor OutMoment ReductionRate Gain SecretionTC DissociationTC PulseAmplitude'.split()
if __name__=='__main__':scan(sys.argv[1])
