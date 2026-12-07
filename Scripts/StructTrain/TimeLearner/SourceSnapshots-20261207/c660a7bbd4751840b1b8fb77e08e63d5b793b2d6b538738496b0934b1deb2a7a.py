import pathlib, xml.etree.ElementTree as ET, collections
root=pathlib.Path(r'Bin/Configs/SpikeSamples/StructTrain/TimeLearnerMatrix')
for f in sorted(root.rglob('Train/Parameters_00.xml')):
    bad=[]
    for e in ET.parse(f).iter():
        cnode=e.find('Capacity')
        if cnode is None: continue
        c=float(cnode.text)
        for k in ('Resistance','RestingResistance','FBResistance'):
            n=e.find(k)
            if n is not None:
                r=float(n.text); q=c*r*2000
                if q<=1: bad.append((e.tag,e.attrib.get('Class',''),k,c,r,q))
    if bad:
        print(f.relative_to(root), 'low-Q-fields',len(bad), 'examples', sorted(set((x[1],x[2],x[3],x[4],x[5]) for x in bad)))
