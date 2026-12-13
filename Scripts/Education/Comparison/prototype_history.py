"""Registration deltas and order of calls on historical PulseLib prototypes."""
import csv,hashlib,collections,re,subprocess
from pathlib import Path
base=Path('Docs/Audit/Branch-History')
repo='.lab/history/Nmsdk-PulseLib.git'
def git(*args):
    return subprocess.check_output(['git','-C',repo,*args]).decode('latin1')
def table(name,head,rows):
    with (base/(name+'.csv')).open('w',newline='',encoding='utf8') as fp:
        csv.writer(fp,lineterminator='\n').writerows([head.split(),*rows])
def clean(src):
    return re.sub(r'/\*.*?\*/|//[^\n]*','',src,flags=re.S)
groups={
 'axon':'15f21dcb 2d4921cb 6479703e 6a0f8416 71ca792b',
 'mixed':'70b8581d 61815884 4feda750 6410f1d8 9502ea5e aea1297a',
 'timing':'5834f281 40f09a2f 35cd0748 780ffc7f 35984a2b 6f12f04a 6f8342a5 c16a4420 f50c5341',
 'defaults':'8c04814f','observer':'28207383 15d9606c','branch':'279116d8',
 'storage':'ccbbb28c 2a91df31 f5e2cc81 7baca5e4 c4d5d5ff',
 'late_default':'d8a07ac3','no_default':'f028122e','synapse':'d09de2a7'}
kind={c:k for k,v in groups.items() for c in v.split()}
with (base/'Parent-Comparison.csv').open(encoding='utf-8-sig') as f:
    pairs=[r for r in csv.DictReader(f) if r['repository']=='Nmsdk-PulseLib'
           and r['path']=='Core/NPulseLibrary.cpp' and r['same']!='True']
rows=[];details=[]
def stats(src):
    names=collections.Counter(re.findall(r'\bUploadClass\s*\(\s*([^,]+),',src))
    calls=[len(re.findall(r'\b'+k+r'\s*\(',src)) for k in ('Default','TakeObject','PopObject','Build','ApplyElementDefaults')]
    return names,calls
for r in pairs:
    x,y=[clean(git('cat-file','blob',r[v+'_blob'])) for v in ('parent','result')]
    a,u=stats(x);b,v=stats(y)
    label=kind[r['commit'][:8]]
    rows.append([r['commit'],r['parent'],r['witness_ref'],label,r['parent_blob'],r['result_blob'],
                 '|'.join(sorted((b-a).elements())),'|'.join(sorted((a-b).elements())),*[j-i for i,j in zip(u,v)]])
    if label!='late_default':continue
    channel=clean(git('show',r['commit']+':Core/NPulseChannel.cpp'))
    body=channel.split('NPulseChannel::ADefault(void)')[1].split('return true;')[0]
    defaults=dict(re.findall(r'\b(Capacity|Resistance|RestingResistance|FBResistance|Type)\s*=\s*([-+.\deE]+);',body))
    assert len(defaults)==5
    for m in re.finditer(r'UploadClass\("([^"]+)",\s*(ch_pos|ch_neg|ch)\s*\)',y):
        name,var=m.groups()
        block=y[:m.start()].split('UploadClass(')[-1]
        if var+'->Default()' not in block:continue
        before,after=block.split(var+'->Default()')
        assert not after.strip(' \t\r\n;')
        cls=re.search(var+r'\s*=\s*std::make_shared<([^>]+)>',before)[1]
        for prop,value in re.findall(var+r'->(\w+)\s*=\s*([-+.\deE]+);',before):
            if prop in defaults:
                details.append([name,cls,prop,value,defaults[prop],float(value)!=float(defaults[prop])])
assert len(rows)==32 and len(set(x[0] for x in details))>=14
table('Prototype-Parents','commit parent ref group before after added removed Default TakeObject PopObject Build ApplyElementDefaults',rows)
table('Prototype-Order','registration constructed_type field before_default channel_base_default different',details)
# Verify Rdk in the actual enclosing repository, not a date approximation.
def source(repository,*args):
    return subprocess.check_output(['git','-C',repository,*args]).decode('latin1')
def pinned(parent,path):
    return source('.lab/history/Nmsdk.git','rev-parse',parent+':'+path).strip()
def method(text,signature):
    return clean(text).split(signature,1)[1].split('\n}',1)[0]
assert len(details)==36 and len({r[0] for r in details})==16 and all(r[-1] for r in details)
paired=[]
for parent in ('93c5cc45ab0','c1031ad1ba3'):
    rev=pinned(parent,'Libraries/Nmsdk-PulseLib')
    rdk=pinned(parent,'Rdk')
    default=method(source('.lab/history/Rdk.git','show',rdk+':Core/Engine/UContainer.cpp'),'bool UContainer::Default(void)')
    assert 'if(!ADefault())' in default
    syn=git('show',rev+':Core/NPulseSynChannel.cpp')
    for cls in ('NPulseSynChannel','NContinuesSynChannel'):
        body=method(syn,'bool '+cls+'::ADefault(void)')
        assert 'NPulseChannel::ADefault()' in body
        assert not re.search(r'\b(Capacity|Resistance|RestingResistance|FBResistance|Type)\s*=',body)
    src=clean(git('show',rev+':Core/NPulseLibrary.cpp'))
    base_src=method(git('show',rev+':Core/NPulseChannel.cpp'),'bool NPulseChannel::ADefault(void)')
    for name,cls,field,value,reset,_ in details:
        fragment=src.split('UploadClass("'+name+'"')[0].split('UploadClass(')[-1]
        statement=re.search(r'\b(ch_pos|ch_neg|ch)->'+field+r'\s*=\s*'+re.escape(value)+';',fragment)
        assert statement and statement[1]+'->Default()' in fragment[statement.end():]
        assert re.search(r'\b'+field+r'\s*=\s*'+re.escape(reset)+';',base_src)
    paired.append([parent,rev,rdk,len(details)])
current=clean(source('Libraries/Nmsdk-PulseLib','show','cdbd9a23:Core/NPulseLibrary.cpp'))
for name in set(d[0] for d in details):
    part=current.split('UploadClass("'+name+'"')
    assert len(part)==2
    fragment=part[0].split('UploadClass(')[-1]
    assert 'TakeObject(' in fragment and '->Default()' not in fragment,name
table('Prototype-Pins','sdk pulselib rdk assignments',paired)
