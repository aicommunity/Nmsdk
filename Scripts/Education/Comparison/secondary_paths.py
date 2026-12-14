"""Resolve the 136 non-unique or empty basename lookups without changing history."""
from secondary_sources import objects,blobs,repo,lab,read,write,Counter,Path,re,sp
from history import git
from functools import lru_cache
import posixpath as posix

@lru_cache(None)
def query(store,key):
    result=objects(store,[key])[key].split()
    return result[0] if result[-1]!='missing' else ''

def module(path):
    if path=='Rdk':return lab/'Rdk.git'
    if path=='Libraries/Nmsdk-PulseLib':return lab/'Nmsdk-PulseLib.git'
    return Path(path)

@lru_cache(None)
def pin(sdk,path):
    mode,kind,oid,actual=git(repo,'ls-tree',sdk,'--',path).strip().split()
    assert (mode,kind,actual)==('160000','commit',path)
    return oid

def carrier(rev):
    r,=[r for r in pins if r['repository']=='Rdk' and r['sha']==rev]
    return next(h for h in r['carriers'].split() if pin(h,'Rdk')==rev)

def related(store,rev,path,short,removed=False):
    other=git(store,'rev-parse',short).strip()
    a,b=(other,rev) if removed else (rev,other)
    cmd=['git','--no-optional-locks','--no-lazy-fetch','-C',str(store),'merge-base','--is-ancestor',a,b]
    if sp.run(cmd).returncode:return 'other-history',other,''
    left=query(store,other+'^:'+path)
    right=query(store,other+':'+path)
    assert bool(left)==removed and bool(right)!=removed,(rev,path,short)
    return ('removed-earlier' if removed else 'added-later'),other,left or right

def resolve(r):
    a,b,c=[r[k] for k in ('tree_commit','cmake','name')]
    oid=ids[a+':'+b].split()[0]
    lines=[x.decode('utf-8','replace').split('#')[0].strip() for x in data[oid]]
    matches=[(i,x) for i,x in enumerate(lines,1) if re.search(r'(?<![\w.-])'+re.escape(c)+r'(?![\w-])',x)]
    assert matches,(a,c)
    i,s=matches[0]
    result=[r[k] for k in ('commit','side','cmake','tree_commit','name','candidates')]+[oid,i,s]
    if c.endswith('_probes.cpp'):
        generator='generate_'+c.replace('extracted_','')[:-4]+'.py'
        assert 'execute_process(' in lines[i-2] and generator in lines[i-2] and 'CMAKE_BINARY_DIR' in s
        path=posix.join(posix.dirname(b),generator)
        blob=query(repo,a+':'+path)
        assert blob
        return result+['generated','Nmsdk',a,path,'',a,'generator',a,blob]
    if c=='llama.cpp':
        assert 'source tree' in s
        return result+['directory','','','','','','','','']
    sdk='';store=repo;rev=a;scope='Nmsdk'
    if a in rdk:
        scope='Rdk'
        if c.startswith(('Register','UPack','Libraries','LlmWrite')):
            sdk=carrier(a)
            path=s.split('${CMAKE_SOURCE_DIR}/')[1].split(')')[0]
            if path.count('/')>=2 and path.startswith('Libraries/'):
                scope='/'.join(path.split('/')[:2])
                path=path[len(scope)+1:]
                store=module(scope)
                rev=pin(sdk,scope)
                assert rev and query(store,rev)==rev
            else:
                scope='Nmsdk';rev=sdk
        elif c=='rdk.qt.cpp':
            path=s.split('/Rdk/')[1]
        elif c=='UADItem.cpp':
            assert any('C_ENGINE_SOURCE_DIR "' in l and '../../../Core/Engine/' in l for l in lines)
            path='Core/Engine/'+c
        else:path=posix.join(posix.dirname(b),c)
    elif c.startswith('UNmsdk'):
        scope='Libraries/Rdk-HardwareLib'
        path=s.split('/Rdk-HardwareLib/')[1]
    elif c in ['ModernContainers.cpp','USettingsReaderWidget.cpp','UEngineControlQt.cpp']:
        scope='Rdk';sdk=a;rev=pin(a,'Rdk');store=module(scope)
        path=s.split('/Rdk/')[1].split('"')[0]
    else:
        sdk=a
        if '${CMAKE_SOURCE_DIR}/App/' in s:path=s.split('}/')[1]
        elif '${CMAKE_SOURCE_DIR}/main.cpp' in s:
            # Both standalone and top-level locations checked separately.
            assert not query(repo,a+':main.cpp')
            path=posix.join(posix.dirname(b),c)
        elif '../main.cpp' in s:path=posix.normpath(posix.join(posix.dirname(b),'../main.cpp'))
        else:path=posix.join(posix.dirname(b),c)
    assert posix.basename(path)==c and rev
    h=query(store,rev+':'+path)
    if h:blobs(store,[h])
    status='exact' if h else 'absent'
    if 'REMOVE_ITEM' in s:status='exclude-existing' if h else 'exclude-absent'
    if c=='UEngineControlQt.cpp':status='standalone-path' if h else 'absent'
    if c=='main.cpp' and '${CMAKE_SOURCE_DIR}/main.cpp' in s:status='both-absent'
    extra=['','','']
    if not h:
        lookup={'UADItem.cpp':'1ed4f8277f8','ModernContainers.cpp':'a1ec03f687',
                'USettingsReaderWidget.cpp':'49d1926be6','UNmsdkUartDeviceHubProtocolPlugin.cpp':'136429d',
                'UNmsdkRadioHubProtocolPlugin.cpp':'0c00063','UNmsdkPixelHubProtocolPlugin.cpp':'eb3a4a9'}
        if c.startswith('test_llm_'):lookup[c]='142bff204da' if 'ambiguity' in c else 'ecfc1055b6e'
        if c in lookup:
            if c.startswith('UNmsdk'):store=module(scope)
            extra=related(store,rev,path,lookup[c],c=='UADItem.cpp')
    return result+[status,scope,rev,path,h,sdk,*extra]

pins=read('Initial-Pins')
rdk={r['sha'] for r in pins if r['repository']=='Rdk'}
rdk.update(r['commit'] for r in read('Archive-Identity') if r['tree_family']=='Rdk')
refs={}
for r in read('Secondary-References'):
    if r['candidates']!='1':
        refs.setdefault(tuple(r[k] for k in ('commit','side','cmake','tree_commit','name')),r)
ids=objects(repo,[r['tree_commit']+':'+r['cmake'] for r in refs.values()])
data=blobs(repo,[r.split()[0] for r in ids.values()])
def review(records):
    # Same terms as secondary_review, including comments and declarations.
    names=('TauM Cm LC_NUMERIC std::stod setlocale strtod from_chars QLocale ReadDouble WriteDouble '
           'PauseChannel IsCalcFinished FinishScope USerStorageXML ParseXmlNumber WriteMatrix ReadMatrix '
           'MatrixNodeText setprecision imbue max_digits10 MVector').split()
    terms=re.compile(rb'\b(?:'+b'|'.join(t.encode() for t in names)+rb')\b')
    entries=[]
    for row in records:
        if row[5]!='0' or row[9] in ('generated','directory'):continue
        h=row[13] or row[17]
        if not h:continue
        store=repo if row[10]=='Nmsdk' else module(row[10])
        lines=blobs(store,[h])[h]
        hits=['%d:%s'%(i,x.decode()) for i,line in enumerate(lines,1) for x in terms.findall(line)]
        entries.append(row[:5]+[row[10],row[12],row[15] or 'at-pin',h,len(lines),len(hits),' '.join(hits)])
    return entries

if __name__=='__main__':
    records=[resolve(r) for r in refs.values()]
    assert len(records)==136
    write('Secondary-Path-Review','commit side cmake tree_commit name scope path relation blob lines count markers',review(records))
    print(Counter(r[9] for r in records))
    for r in records:
        if not r[13] and r[9] not in ('generated','directory'):print(r[4],r[9],r[15])
    write('Secondary-Paths','commit side cmake tree_commit name candidates cmake_blob line expression status scope revision path blob sdk relation evidence_revision evidence_blob',records)
