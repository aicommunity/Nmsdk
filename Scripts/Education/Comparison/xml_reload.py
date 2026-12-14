"""Validate the public release against the earlier release on private project copies."""
from pathlib import Path
import csv,sys,hashlib
import shape_release

audit=shape_release.audit

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(name,fields,rows):
    with (audit/('XML-'+name+'.csv')).open('w',encoding='utf-8-sig',newline='') as stream:
        csv.writer(stream,lineterminator='\n').writerows([fields.split(),*rows])

def profile(base,reference):
    def compare(name,header,rows):
        if name!='Release':
            with (audit/('Shape-'+name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
                prior=list(csv.reader(stream))
            assert prior==[header.split()]+[list(map(str,row)) for row in rows],name
        save('Reload-'+name,header,rows)
    shape_release.table=compare
    shape_release.release(base,reference)

def evidence(base,prior):
    def records(name):
        with (audit/(name+'.csv')).open(encoding='utf-8-sig',newline='') as stream:
            return list(csv.DictReader(stream))
    for label,folder in [('Shape',prior),('XML-Reload',base)]:
        for record in records(label+'-Release'):
            assert sha(folder/'Bin/Platform/Win'/record['file'])==record['sha256']
    projects=records('XML-Reload-Projects')
    assert len(projects)==76 and all(r['exit']=='0' and not r['missing_classes'] for r in projects)
    files=[]
    for i,project in enumerate(projects):
        copies=[folder/'profiles'/str(i) for folder in (prior,base)]
        for d in copies:
            assert (d/'verified').read_text(encoding='utf8')==project['project']
            assert b'waiting timed out' not in (d/'run.log').read_bytes()
        def names(d):
            return sorted(f.name for f in d.iterdir() if f.is_file() and f.name.lower().startswith(('model','parameters','interface')) and f.suffix.lower()=='.xml')
        names1,names2=map(names,copies)
        assert names1==names2 and names1
        for name in names1:
            original=Path('Bin')/project['project']/name
            old,new=[d/name for d in copies]
            files.append([project['project'],name,sha(original),sha(old),sha(new),
                          old.read_bytes()==new.read_bytes(),original.read_bytes()!=new.read_bytes()])
    save('Reload-Files','project file input_sha256 previous_sha256 current_sha256 identical changed_from_input',files)
    print('XML files',len(files),'byte-identical',sum(r[-2] for r in files))
    assert all(r[-2] for r in files)
    from collections import Counter
    updates={(r['file'],r['xpath']):r['current_status'] for r in records('XML-Reload-Deltas')}
    counts=Counter()
    for r in records('Configuration-Decisions'):
        status=updates.get((r['project'],r['xpath']),r['full_status'])
        counts[r['action'],status]+=1
    assert sum(counts.values())==21770
    for status in ('changed','equal','unavailable'):
        assert sum(counts[a,status] for a in ('restore','review'))==sum(int(r[status]) for r in projects)
    save('Reload-Totals','action status values',[[a,s,n] for (a,s),n in sorted(counts.items()) if n])
    print(counts)

if __name__=='__main__':
    base,reference,prior=[Path(x).resolve() for x in sys.argv[1:]]
    profile(base,reference)
    evidence(base,prior)
