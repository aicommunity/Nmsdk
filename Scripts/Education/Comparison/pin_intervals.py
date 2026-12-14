"""Locate unresolved submodule pins in all reachable superproject trees and bound their intervals."""
from parallel_parents import read,lab,write,git,objects,repos,Counter,defaultdict
from datetime import datetime
import hashlib

# Compare the nearest *available* pins on the same first-parent chain.
ranges=[('Rdk','c9946fe679d0','4fbe46e5b9b4'),('Rdk','ba8ad19ef6d8','29deefa9ab5e'),
        ('Nmsdk-Bin','8a2c73a9308c','581f12254bba'),('Nmsdk-PulseLib','d5a02679718a','e8dfed553f38')]

def run():
    missing={x['sha']:x['repository'] for x in read('Repository-Coverage') if x['status']=='missing'}
    recovery={x['sha']:x for x in read('Recovery') if x['sha'] in missing}
    assert len(missing)==6 and all('not our ref' in recovery[h]['reply'] for h in missing)
    for r in repos:
        check=objects(lab/(r+'.git'),missing)
        assert all(v.endswith(' missing') for v in check.values()),r
    sdk=lab/'Nmsdk.git'
    graph={};children=defaultdict(set)
    for line in git(sdk,'log','--all','--topo-order','--format=%H%x09%P%x09%cI%x09%s').splitlines():
        c,parents,date,title=line.split('\t',3)
        graph[c]=(parents.split(),date,title)
        for p in parents.split():children[p].add(c)
    intervals=[];revisions=[];carrier=[];changed=[];seen=set()
    for repo in sorted(set(missing.values())):
        path=repos[repo][0]
        db=lab/(repo+'.git')
        raw=objects(sdk,[c+':'+path for c in graph])
        links={c:raw[c+':'+path].split()[0] for c in graph}
        # cat-file may report a missing object for a gitlink even when
        # the superproject tree contains its hash. Read the tree directly.
        tree=git(sdk,'log','--all','--full-history','-m','--no-abbrev','--raw',
                 '--format=!%H','--no-renames','--',path)
        candidates=set()
        for line in tree.splitlines():
            if line.startswith('!'):c=line[1:];continue
            if line.startswith(':') and line.split()[3] in missing:candidates.add(c)
        hits={c for c,pin in links.items() if pin in missing}
        def real(c):
            if links[c] not in missing and ':' in links[c]:
                x=git(sdk,'ls-tree',c,'--',path)
                links[c]=x.split()[2] if x.startswith('160000 ') else ''
            return links[c]
        todo=list(candidates)
        checked=set()
        while todo:
            c=todo.pop()
            if c in checked:continue
            checked.add(c)
            if real(c) in missing:
                hits.add(c)
                todo.extend(children[c])
        for c in sorted(hits,key=lambda c:(graph[c][1],c)):
            h=real(c)
            ps,date,title=graph[c]
            assert missing[h]==repo
            carrier.append([repo,h,c,date,title,' '.join(ps),' '.join(real(p) for p in ps)])
        for h in sorted(k for k in missing if missing[k]==repo):
            pins=[c for c in hits if real(c)==h]
            first,=[c for c in pins if all(real(p)!=h for p in graph[c][0])]
            after,=set(t for c in pins for t in children[c] if real(t)!=h)
            before=first
            while real(before) in missing:
                before=graph[before][0][0]
            end=after
            while real(end) in missing:
                end,=children[end]
            start_id=real(before);end_id=real(end)
            assert any(r==repo and start_id.startswith(a) and end_id.startswith(b) for r,a,b in ranges)
            segment=git(db,'log','--format=%H%x09%aI%x09%cI%x09%s',start_id+'..'+end_id).splitlines()
            diffs=[]
            for row in segment:
                rev,author,created,subject=row.split('\t',3)
                gap=(datetime.fromisoformat(graph[first][1])-datetime.fromisoformat(author)).total_seconds()
                diffs.append((abs(gap),rev,gap))
                if rev in seen:continue
                seen.add(rev)
                parent,=git(db,'show','-s','--format=%P',rev).split()
                files=git(db,'diff','--name-only',parent,rev).splitlines()
                revisions.append([repo,rev,parent,author,created,subject,len(files)])
                for f in files:changed.append([repo,rev,f])
            _,candidate,seconds=min(diffs)
            intervals.append([repo,h,len(pins),first,graph[first][1],after,graph[after][1],start_id,end_id,candidate,seconds])
    assert len(intervals)==6
    write('Pin-Intervals','repository missing carriers introduced since replaced until available_before available_after closest_author_time_commit gap_s',intervals)
    write('Pin-Carriers','repository missing superproject date subject parents parent_links',carrier)
    write('Pin-Neighbours','repository commit parent author_time commit_time subject files',revisions)
    write('Pin-Files','repository commit path',changed)
    print(len(graph),len(carrier),len(revisions),len(changed))
    for row in intervals:print(row[0],row[1][:10],row[2],row[-2][:10],row[-1])

if __name__=='__main__':run()
