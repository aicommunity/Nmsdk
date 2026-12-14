"""Repeat historical gitlink enumeration after retrieving the archived superproject tips."""
from history import *
coverage=list(csv.DictReader((out/'Repository-Coverage.csv').open(encoding='utf-8-sig')))
raw=git(lab/'Nmsdk.git','log','--all','-m','--full-history','--raw','--no-abbrev','--no-renames','--format=','--',*[r[0] for r in list(repos.values())[1:]])
links=defaultdict(set)
for x in raw.splitlines():
    if not x.startswith(':'):continue
    for md,h in zip(x.split()[:2],x.split()[2:4]):
        if md.strip(':')=='160000':links[x.split('\t')[-1]].add(h)
records=[]
for n,(path,_,_) in list(repos.items())[1:]:
 old={x['sha'] for x in coverage if x['repository']==n and x['ref']=='gitlink'}
 new=links[path]-old
 if new:
    states=git(lab/(n+'.git'),'cat-file','--batch-check=%(objectname) %(objecttype)',stdin=''.join(h+'\n' for h in sorted(new)))
    for row in states.splitlines():
        h,typ=row.split()
        records.append([n,'Nmsdk','gitlink',h,'available' if typ=='commit' else 'missing'])
 print(n,len(links[path]),len(new),Counter(r[-1] for r in records if r[0]==n),flush=True)
write('Rechecked-Links','repository source ref sha status',records)
