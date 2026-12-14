from history import *
from native import read
import lxml.etree as et
import math
def rows(name):return list(csv.DictReader((out/(name+'.csv')).open(encoding='utf-8-sig')))
h=rows('File-History')
p=rows('Configuration-Decisions')
byname=defaultdict(list)
for r in p:byname[r['project']].append(r)
branch=defaultdict(list)
for r in h:
 if r['repository']=='Nmsdk-Bin' and r['relative_to_base']=='parallel':branch[r['path']].append(r)
legacy_paths=defaultdict(set)
for x in csv.DictReader((out.parent/'Numeric-Parameters-Integrity.csv').open(encoding='utf-8-sig')):
    legacy_paths[x['project']].add(x['source'])
parts=[]; stats=Counter()
for file,items in byname.items():
 d=read(Path('Bin')/file).getroottree()
 n={d.getpath(a):a for a in d.iter() if a.get('Type') in ('float','double','d','f')}
 compare={}
 names={file}|legacy_paths[file]
 tails={tuple(Path(name).parts[-2:]) for name in names}
 group=[v for path,entries in branch.items() if path in names or tuple(Path(path).parts[-2:]) in tails for v in entries]
 for v in group:
    sha=v['new_blob']
    if sha=='0'*40:continue
    data=sp.check_output(['git','-C',str(lab/'Nmsdk-Bin.git'),'--no-lazy-fetch','cat-file','blob',sha])
    try:tree=et.fromstring(data,et.XMLParser(encoding='windows-1251',resolve_entities=False)).getroottree()
    except et.XMLSyntaxError:continue
    compare[v['sha'][:10]+('' if v['path'] in names else '?')]={tree.getpath(a):a.text for a in tree.iter() if a.get('Type') in ('float','double','d','f')}
 for r in items:
    key=r['xpath'];e=n[key];name=e.tag
    owner=e.getparent().getparent()
    root=owner.getparent().getparent()
    row=[]
    for sha,tree in compare.items():
        val=tree.get(key)
        if val:
            try:val=float(val.replace(',','.'))
            except ValueError:pass
        label='missing' if val==None else 'pre' if val==float(r['pre_bfb7']) else 'post' if val==float(r['post_bfb7']) else 'different'
        stats[label]+=1;row.append(f'{sha}={val} ({label})')
    r.update(owner=owner.get('Class',''),parent=root.get('Class',''),parallel=' / '.join(row))
    if r['action']=='review':
        equal=r['status']=='changed' and float(r['saved_after_run'])==float(r['pre_bfb7'])
        if equal:
            r['evidence']={'Delay':'NNeuronTrainer: Delay + InputPattern[i], regenerated pre-save value','PatternDuration':'NLogicalNot: 1/SpikesFrequency - pulse_length, regenerated pre-save value'}.get(name,'regenerated pre-save value, cause unresolved')
        elif name=='Delay':r['evidence']='-0.1 s across family, likely dependent offset; runtime not observed'
        elif name in ('DissociationTC','SecretionTC'):r['evidence']='new constants coincide with the default pair (1 ms, 5 ms); historical intent unresolved'
        elif name in ('PulseLength','TypicalPulseDuration'):r['evidence']='1 ms matches common pulse duration; intent unresolved'
        elif name=='Frequency':r['evidence']='zero persisted; disabled source or truncation unresolved'
        r['decision']='retain XML, verify parent setting' if equal else 'retain, no automatic replacement'
        parts.append(list(r.values()))
write('Configuration-Decisions',' '.join(p[0]),[list(r.values()) for r in p])
write('Disputed-Values',' '.join(p[0]),parts)
print(len(p),len(parts),stats,Counter((r['owner'],r['parent']) for r in p if r['status']=='changed'))
# Check the actual format of the ten historical numeric element names.
legacy=[]
for i in rows('Legacy-Interface'):
 data=sp.check_output(['git','-C','Bin','--no-lazy-fetch','show',i['revision']+':'+i['file']])
 safe,n=re.subn(rb'<(/?)(\d+)(?=[\s/>])',rb'<\1numeric_\2',data)
 result='parse after local renaming'
 try:et.fromstring(safe,et.XMLParser(encoding='windows-1251',resolve_entities=False))
 except et.XMLSyntaxError as exc:result=str(exc)
 legacy.append([*list(i.values())[:5],n,result])
write('Legacy-Interface','file revision line fragment problem numeric_tags diagnostic',legacy)
