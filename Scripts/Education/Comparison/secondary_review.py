"""Cross-check secondary decisions against edits and resolved source objects."""
from parallel_parents import read,write,lab,blobs,Counter,defaultdict,zero
import re

def main():
    transitions={(r['commit'],r['path']):r for r in read('Secondary-Nmsdk') if r['finding']=='no-target-markers'}
    bykey=defaultdict(list)
    for r in read('Secondary-Ranges'):bykey[r['commit'],r['path']].append(r)
    assert len(bykey)==941 and transitions.keys()==bykey.keys()
    for k,records in bykey.items():
        ref=transitions[k]
        assert sum(int(x['count']) for x in records)==int(ref['edited_lines'])
        assert all(x['blob']==ref[x['side']] and x['parent']==ref['parent'] for x in records)
    refs=read('Secondary-References')
    unresolved=read('Secondary-Unresolved')
    assert len(unresolved)==sum(not x['blob'] for x in refs)
    names=defaultdict(set)
    sources=[];tests=[];markers=[]
    patterns={
        'numbers':rb'\b(?:TauM|Cm|LC_NUMERIC|std::stod|setlocale|strtod|from_chars|QLocale|ReadDouble|WriteDouble)\b',
        'control':rb'\b(?:PauseChannel|IsCalcFinished|FinishScope)\b',
        'xml':rb'\b(?:USerStorageXML|ParseXmlNumber|WriteMatrix|ReadMatrix|MatrixNodeText)\b',
        'stream':rb'\b(?:setprecision|imbue|max_digits10|MVector)\b',
    }
    for repo in sorted({r['repository'] for r in refs if r['blob']}):
        subset=[r for r in refs if r['repository']==repo]
        raw=blobs(lab/(repo+'.git'),[r['blob'] for r in subset])
        for r in subset:names[repo,r['blob']].add(r['source'])
        for h,lines in raw.items():
            if h==zero:continue
            paths=' | '.join(sorted(names[repo,h]))
            n=0
            found=Counter()
            for i,line in enumerate(lines,1):
                m=re.search(rb'^\s*TEST(?:_F|_P)?\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)',line)
                if m:
                    tests.append([repo,h,paths,i,m[1].decode(),m[2].decode()])
                    n+=1
                for group,pat in patterns.items():
                    matches=re.findall(pat,line)
                    if matches:
                        found[group]+=1
                        markers.append([repo,h,paths,i,group,' '.join(x.decode() for x in matches)])
            sources.append([repo,h,paths,len(lines),n,*[found[g] for g in patterns]])
    assert len(sources)==len(names)
    write('Secondary-Sources','repository blob paths lines test_declarations '+' '.join(patterns),sources)
    write('Secondary-Tests','repository blob paths line suite test',tests)
    write('Secondary-Markers','repository blob paths line group markers',markers)
    print(len(names),len(tests),Counter(x[-2] for x in markers))
if __name__=='__main__':main()
