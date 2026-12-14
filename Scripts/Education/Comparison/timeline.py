"""Produce a path and change index without switching any checkout."""
from history import *
from datetime import datetime
import hashlib,difflib
read=lambda p:list(csv.DictReader(p.open(encoding='utf-8-sig')))
sources=read(out/'Repository-Coverage.csv')
numeric=read(out.parent/'Numeric-Parameters-Integrity.csv')
rows=[]; changes=[];issues=[]
def inspect(name,path,base,fix):
 d=lab/(name+'.git')
 files=set(git(path,'diff','--name-only',base,fix).splitlines())
 if path=='.':files={p for p in files if p.startswith(('App/','Scripts/'))}
 if path=='Bin':files.update(r['source'] for r in numeric)
 if name=='Rdk':files.update(('Core/Application/UEngineControl.cpp','Core/Serialize/USerStorageXML.h','Core/Math/MDMatrix.h'))
 if name.endswith('PulseLib'):files.update('Core/'+p+'.cpp' for p in ['NPulseNeuron','NPulseLTZone','NPulseLTZoneCommon','NPulseSynapse','NPulseChannel','NPulseMembrane','NPulseChannelIaF','NPulseChannelCommon','NPulseChannelClassic','NPulseChannelCable'])
 parent=set(git(d,'rev-list',base).splitlines())
 cutoff=git(d,'show','-s','--format=%cI',fix).strip()
 labels=defaultdict(set)
 for x in sources:
    if x['repository']==name and x['status']=='available':labels[x['sha']].add(x['ref'])
 def prefer(s):return (s in ('gitlink','reflog'),s.startswith('refs/tags'),len(s),s)
 # Propagate one witness ref per ancestor. All tips remain in the coverage ledger.
 for row in git(d,'rev-list','--all','--topo-order','--parents').splitlines():
    h,*ps=row.split()
    if labels[h]:
        tag=min(labels[h],key=prefer)
        for p in ps:labels[p].add(tag)
 suffix={('/'.join(p.split('/')[-2:]) if path=='Bin' else p.split('/')[-1]).lower() for p in files}
 args=[] if path=='Bin' else ['--',*[':(glob)**/'+s.split('/')[-1] for s in {p.split('/')[-1] for p in files}]]
 raw=git(d,'log','--all','--full-history','-m','--no-abbrev','--no-renames','--raw','--format=!%H|%P|%cI|%s',*args)
 ids=defaultdict(set); data=[]; peers=defaultdict(list)
 for x in raw.splitlines():
    if x.startswith('!'): h,parents,when,title=x[1:].split('|',3);continue
    if not x.startswith(':') or datetime.fromisoformat(when)>=datetime.fromisoformat(cutoff):continue
    info,f=x.split('\t',1)
    _,_,a,b,op=info.split()
    if path=='Bin' and not f.lower().endswith('.xml'):continue
    data.append((h,parents,when,title,f,a,b,op))
    for k in (a,b):
        if k!='0'*40:ids[k].add(f)
    if f in files or '/'.join(f.split('/')[-2:]).lower() in suffix or (path!='Bin' and f.split('/')[-1].lower() in suffix):
        files.add(f)
 if path=='Bin':
    for k,s in ids.items():
        if len(s)<12 and s.intersection(files):files.update(s)
 wanted=set()
 for h,ps,when,title,f,a,b,op in data:
    if f in files:wanted.update((a,b))
 wanted.discard('0'*40)
 content={}
 proc=sp.Popen(['git','-C',str(d),'--no-lazy-fetch','cat-file','--batch'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL)
 for k in sorted(wanted):
    proc.stdin.write(k.encode()+b'\n');proc.stdin.flush()
    info=proc.stdout.readline().split()
    if info[-1]==b'missing':issues.append((name,k));continue
    blob=proc.stdout.read(int(info[-1])+1)[:-1]
    if path!='Bin':content[k]=blob.decode('utf-8','replace').splitlines()
 proc.stdin.close();proc.wait()
 missing={k for repo,k in issues if repo==name}
 seen=set()
 for h,parents,when,title,f,a,b,op in data:
    if f not in files or (h,f,a,b) in seen:continue
    seen.add((h,f,a,b))
    funcs=set();digest='';state='available'
    if a in missing or b in missing:state='blob missing'
    elif path!='Bin':
        delta=list(difflib.unified_diff(content.get(a,[]),content.get(b,[]),n=0))
        changed='\n'.join(x for x in delta[2:] if x.startswith(('+','-')))
        digest=hashlib.sha256(re.sub(r'\s','',changed).encode()).hexdigest()[:16]
        pos=0;func=''
        for x in delta:
            if x.startswith('@@'):
                end=int(x.split('+',1)[1].split(',')[0].split()[0])
                for line in content.get(b,[])[pos:end]:
                    if re.match(r'^(?:[\w:<>,*&]+\s+)+[\w:~]+[ (]',line) and '(' in line:func=line.split('(')[0].strip()
                if func:funcs.add(func)
                pos=end
    else:digest=a[:9]+'-'+b[:9]
    tag=min(labels[h],key=prefer,default='tag/indirect')
    rel='ancestor' if h in parent else 'parallel'
    row=(name,tag,h,parents,when,f,op,rel,title,' | '.join(sorted(funcs))[:510],a,b,digest,state)
    rows.append(row)
    if re.search('xml|numeric|float|precision|local[e]?|decimal|matrix|pause|wait|synapse|stabili|round.trip|timeconstant|presynap|[Лл]окал|точност|пауз|синап|CSNM',title,re.I) and rel=='parallel':
        changes.append(row)
 print(name,len(files),len(seen),len(missing),flush=True)
 header='repository witness_ref sha parents time path diff relative_to_base subject functions old_blob new_blob change_id availability'
 write('File-History',header,rows)
 write('Parallel-Changes',header,changes)
 write('Missing-Objects','repository blob',issues)
if __name__=='__main__':
 for n,r in repos.items():inspect(n,*r)
