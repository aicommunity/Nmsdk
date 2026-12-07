import pathlib, xml.etree.ElementTree as ET, collections
root = pathlib.Path(r'Bin/Configs/SpikeSamples/StructTrain/TimeLearnerMatrix')
files = list(root.rglob('Train/Parameters_00.xml'))
combo = collections.Counter(); per_file = collections.Counter(); bad_examples=[]
for f in files:
    bad = []
    for e in ET.parse(f).iter():
        cnode=e.find('Capacity')
        if cnode is None: continue
        c=float(cnode.text)
        for key in ('Resistance','RestingResistance','FBResistance'):
            node=e.find(key)
            if node is None: continue
            r=float(node.text); q=c*r*2000
            combo[(c,r,key,q<=1.0)] += 1
            if q<=1.0: bad.append((c,r,key,q))
    if bad: per_file[str(f.relative_to(root))]=len(bad)
print('files',len(files),'files_with_any_Q_le_1',len(per_file))
print('unique_capacity_R_field_and_Q_le1')
for row,n in sorted(combo.items()): print(row,n)
print('lowest_Q_examples')
for f in files:
    for e in ET.parse(f).iter():
        cnode=e.find('Capacity')
        if cnode is None: continue
        c=float(cnode.text)
        for key in ('Resistance','RestingResistance','FBResistance'):
            node=e.find(key)
            if node is not None:
                r=float(node.text); q=c*r*2000
                if q<=1: bad_examples.append((q,str(f.relative_to(root)),c,r,key))
print(*sorted(bad_examples)[:15],sep='\n')
