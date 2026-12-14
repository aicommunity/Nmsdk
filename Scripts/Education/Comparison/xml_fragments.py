"""Trace fragment operations in every available Rdk XML file revision and its parents."""
from parallel_parents import read,objects,blobs,zero,lab
from xml_history import write,digest
import re

def methods(lines):
    found={}
    for i,line in enumerate(lines):
        match=re.match(rb'bool USerStorageXML::(Load|LoadToNode|LoadFieldsToNode)\((.*)\)',line)
        if not match:continue
        name,params=match.groups()
        kind='move' if b'&&' in params else 'storage' if b'USerStorageXML' in params else 'string'
        key=name.decode()+'_'+kind
        j=next(j for j in range(i+1,len(lines)) if lines[j].startswith(b'}'))
        assert key not in found
        body=b'\n'.join(lines[i:j+1])
        found[key]=re.sub(rb'\s+',b'',re.sub(rb'//[^\n]*',b'',body))
    return found

def trace():
    db=lab/'Rdk.git'
    path='Core/Serialize/USerStorageXML.cpp'
    versions=[r for r in read('File-History') if r['repository']=='Rdk' and r['path']==path]
    ids={sha for r in versions for sha in [r['sha'],*r['parents'].split()]}
    lookup=objects(db,[sha+':'+path for sha in ids])
    assert all(v.endswith(' blob') for v in lookup.values())
    indexed={s:lookup[s+':'+path].split()[0] for s in ids}
    indexed['']=zero
    content=blobs(db,indexed.values())
    parsed={k:methods(v) for k,v in content.items()}
    rows=[]
    for r in versions:
        after=indexed[r['sha']]
        assert after==r['new_blob']
        for parent in r['parents'].split() or ['']:
            before=indexed[parent]
            a,b=parsed[before],parsed[after]
            changed=[f for f in sorted(set(a)|set(b)) if a.get(f)!=b.get(f)]
            key='LoadToNode_string'
            body=b.get(key,b'')
            clear=min([body.index(s) for s in [b'DelNodeInternalContent(',b'CurrentNode.deleteNodeContent('] if s in body],default=-1)
            parse=body.find(b'XMLNode::parseString(')
            rows.append([r['sha'],r['time'],r['relative_to_base'],r['witness_ref'],parent,before,after,
                         ' '.join(changed),digest(body) if body else '',0<=clear<parse,
                         b'CurrentNode.isEmpty()' in body,b'XMLResults' in body,
                         b'\\xef\\xbb\\xbf' in body,b'deepCopy()' in b.get('LoadToNode_storage',b'')])
            if changed and len(r['parents'].split())<2:print(r['sha'][:10],*changed)
    write('Fragments','commit date relation witness parent before after changed string_signature clear_before_parse checks_cursor checks_status bom_literal copies_storage',rows)
    print(len(versions),len(rows),len(parsed)-1)

def compare():
    data=read('XML-Results')
    scores={r['version']:{} for r in data}
    for r in data:scores[r['version']][r['suite']+'.'+r['test']]=r['result']=='pass'
    pairs=[('1812624ff7','8ebf64dd39'),('756b75b074','cb6fe50da9'),('cb6fe50da9','561986e9f3'),
           ('78e51a9b87','2732a08a83'),('460e2f3ce9','1ae99fef95'),('01d40aba6e','1baf0a7956'),
           ('1baf0a7956','da4f2b9ef6'),('ec9047ebd7','selected')]
    rows=[]
    for parent,key in pairs:
        a,b=scores[parent],scores[key]
        assert a.keys()==b.keys() and len(a)==28
        plus=[f for f in a if b[f] and not a[f]]
        minus=[f for f in a if a[f] and not b[f]]
        rows.append([parent,key,sum(a.values()),sum(b.values()),' '.join(plus),' '.join(minus)])
        print(*rows[-1])
    write('Transitions','before after before_pass after_pass gained lost',rows)

def release(folder,runtime):
    from xml.etree import ElementTree as ET
    records=[]
    for result in sorted(folder.glob('Test_*.xml')):
        binary=runtime/(result.stem+'.exe')
        sha=digest(binary.read_bytes())
        tree=ET.parse(result)
        for t in tree.findall('.//testcase'):
            assert t.get('status')=='run' and t.get('result')=='completed' and t.find('failure') is None
            records.append([result.stem,t.get('classname'),t.get('name'),'pass',sha])
    assert len(records)==37 and len({r[0] for r in records})==6
    write('Release','executable suite test result exe_sha256',records)

if __name__=='__main__':
    import sys
    trace()
    compare()
    if '--release' in sys.argv:
        release(lab.parent/'xml-variants',lab.parent/'b/runtime/Release')
