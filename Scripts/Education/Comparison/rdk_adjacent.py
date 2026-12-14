"""Trace Rdk source changes outside the original file index before both fixes."""
import hashlib
import re
from collections import Counter
from parallel_parents import blobs, objects, zero, git, lab, read, write

p=lab/'Rdk.git'
args=['--all','^f0d6078d0a','--before=1797083098','--full-history','-m','--no-renames']
pattern=r'\b(?:SetPropertyValue|GetPropertyValue|SetNodeAttribute|GetNodeAttribute|ReadXmlNumbers|ParseXmlNumber|NormalizeMatrixPropertyText|NormalizeDecimalSeparatorsInPlace|SetDataDirect|strtoull|strtoul|strtoll|stod|stof|stoi|stol|atoi|atol|ntoa|sntoa|imbue|setlocale|WaitForComplete|WaitForStateChange|Pause|WaitForSingleObject|PauseAll|SetCalcFinished)\b|PauseChannel|WaitFor|IsCalcFinished|[Ll]ocale|LC_NUMERIC|precision|[Ss]et[Pp]recision|[Ss]trtod|[Ss]trtof|[Aa]tof\(|[Ss]trtol|[Ss]scanf|[Ss]printf|[Tt]o[Dd]ouble|from_chars|to_chars|[Tt]o[Ff]loat|[Ss]et[Nn]ode[Tt]ext|[Gg]et[Nn]ode[Tt]ext|[Ss]et[Aa]ttribute|[Gg]et[Aa]ttribute'
covered=set(r['path'] for r in read('File-History') if r['repository']=='Rdk')
assert int(git(p,'show','-s','--format=%ct','29a574885d'))==1797083099
assert int(git(p,'show','-s','--format=%ct','f71aa2ec0b'))==1797083099
allcommits={x.split()[0]:x.split()[1:] for x in git(p,'rev-list','--parents',*args[:3]).splitlines()}
pairs=set()
for line in git(p,'log',*args,'--format=@@%H','--raw','--no-abbrev','--','*.cpp','*.h','*.py').splitlines():
 if line.startswith('@@'): c=line[2:]
 if line.startswith(':'):
  path=line.split('\t',1)[1]
  if path not in covered:pairs.add((c,path))
obj=objects(p,[h+':'+f for c,f in pairs for h in [c]+allcommits[c]])
def oid(h,f):
 name=h+':'+f
 assert obj[name]==name+' missing' or obj[name].endswith(' blob')
 return zero if obj[name]==name+' missing' else obj[name].split()[0]
trans={}
for c,f in sorted(pairs):
 after=oid(c,f)
 parents=allcommits[c]
 if any(oid(h,f)==after for h in parents):continue
 for h in parents:trans[c,h,f]=oid(h,f),after
data=blobs(p,[h for pair in trans.values() for h in pair])
def matches(a,b):
 old,new=map(lambda h:Counter(x.strip() for x in data[h]),[a,b])
 return [(sign,x) for sign,delta in [('+',new-old),('-',old-new)] for x in delta if re.search(pattern,x.decode(errors='replace'))]
hits={k:matches(*v) for k,v in trans.items()}
hits={k:v for k,v in hits.items() if v}

def group(c,f,b):
    if b==zero and c.startswith(('3272e332f0','49d1926be6')):
        return 'removed-platform'
    if 'Recording/' in f:
        return 'recording'
    if f.endswith('/UComponentsListWidgetModern.cpp'):
        assert c.startswith('4d93d8df09')
        return 'editor-precision'
    if f.endswith('/UPortableXmlType.cpp'):
        return 'portable-integers'
    if f.endswith('/UTestManager.cpp'):
        return 'test-manager'
    if f.endswith('/UEngineStateThread.cpp'):
        return 'log-stop'
    if f.endswith(('/UEngineControl.h','/UEngineControlThread.h','/UMtWorker.cpp','/UMtWorker.h','/UAppCore.h')):
        return 'control-api'
    if f.endswith(('/UNet.cpp','/UXMLEnvSerialize.h','/UXMLEnvSerialize.cpp')):
        return 'metadata'
    if f.startswith('GUI/') or f.endswith('/UClassImageRegistry.cpp'):
        return 'gui-context'
    return 'names-indices-logs'

methods={
    'Core/Engine/UProperty.h': b'virtual bool Load(',
    'Core/Engine/UComponent.cpp': b'void UComponent::SetPropertyValue(',
    'Core/Engine/UEngine.cpp': b'int UEngine::Model_SetComponentPropertyValue(',
}

def method_id(f,oid):
    body=b'\n'.join(data[oid])
    start=body.index(methods[f])
    fn=body[start:body.index(b'\n}',start)]
    if f.endswith('UProperty.h'):
        # Match the two XML branches, excluding the old optional binary block.
        assert len(re.findall(rb'operator >> \(\*xml,temp\);\s*(?:try\s*\{\s*)?SetData\(temp\);',fn))==2
    elif f.endswith('UComponent.cpp'):
        assert len(re.findall(rb'(?m)^\s*property->Load\([^\n]+,true\);',fn))==2
    else:
        assert re.search(rb'cont->SetPropertyValue\(paramname,buffer\);\s*res=RDK_SUCCESS;',fn)
    return hashlib.sha256(fn).hexdigest()

review=[]
load=[]
for k,(a,b) in trans.items():
    c,h,f=k
    if f in methods:
        load.append([c,h,a,b,method_id(f,a),method_id(f,b),f])
    if k not in hits:
        continue
    markers=[]
    for sign,line in hits[k]:
        markers.extend(sign+token for token in re.findall(pattern,line.decode(errors='replace')))
    review.append([c,h,f,a,b,group(c,f,b),' '.join(sorted(set(markers)))])
assert len(allcommits)==348 and len(pairs)==2781 and len(trans)==1329
assert len(review)==95 and sum(x[-1].endswith('UProperty.h') for x in load)==39
print(Counter(r[5] for r in review))
for f in methods:
    entries=[r for r in load if r[-1]==f]
    print(f,len(entries),len({v for r in entries for v in r[2:4]}),len({v for r in entries for v in r[4:6]}))
write('Rdk-Adjacent','commit parent path before after group markers',review)
write('Rdk-Property-Load','commit parent before after method_before_sha256 method_after_sha256 path',load)
