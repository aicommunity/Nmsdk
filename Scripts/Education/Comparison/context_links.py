"""Second pass over same-name build and application files, including snapshots."""
from parallel_parents import read,blobs,lab,Counter,defaultdict,zero,write
import re
items={(r['commit'],r['file']):r for r in read('Context-Review') if r['scope'] in ['build','snapshot','other-main']}
ps=defaultdict(list)
for r in read('Parent-Comparison'):
 k=(r['commit'],r['path'])
 if k in items:ps[k].append(r)
refs={b for a in ps.values() for r in a for b in (r['parent_blob'],r['result_blob'])}
content=blobs(lab/'Nmsdk.git',refs)
def lines(sha):return Counter(x.strip().decode('utf8',errors='replace') for x in content[sha] if x.strip())
def changes(k):
 p,=ps[k]
 n=lines(p['result_blob']);old=lines(p['parent_blob'])
 return (n-old,old-n)

tests={
    'Test_MVectorStream.cpp':'MVectorStream',
    'Test_MDMatrixResize.cpp':'MDMatrixResize',
    'Test_Rdk_PortableXml.cpp':'PortableXml',
    'Test_PulseLib_DendrNumericalPreview.cpp':'DendrNumericalPreview'
}
pattern=r'(?i)locale|fp:|ffast-math|fast_math|msvc_runtime|pausechannel|xml|mdmatrix|mvector|precision|setlocale|timeout|floating.point|real.number|numeric|threadsafe|nmsdk_education'
flags=r'(?i)fp:|ffast-math|fast_math|threadsafe|nmsdk_education|setlocale|pausechannel'
changesets=[];matched=[]
for key,entry in items.items():
    c,path=key
    r,=ps[key]
    p,q=r['parent_blob'],r['result_blob']
    scope=entry['scope']
    kind='created' if p==zero else 'removed' if q==zero else 'edited'
    inc,dec=changes(key)
    related=set()
    if scope=='build':
        for count,sign in [(inc,'+'),(dec,'-')]:
            for line,n in count.items():
                if not re.search(pattern,line):continue
                test=next((v for t,v in tests.items() if t in line),'')
                assert not re.search(flags,line),line
                if test:related.add(test)
                role=test or ('test duration' if 'TIMEOUT' in line else
                    'runtime library' if 'MSVC_RUNTIME' in line else
                    'test registration' if 'Test_' in line else 'source or dependency')
                matched.append([c,path,sign,n,line,role])
        reason='Check linked test' if related else 'Other build definitions'
    elif scope=='snapshot':
        assert kind!='edited'
        reason='Whole GUI snapshot'
    elif kind!='edited':
        reason='Whole application snapshot'
    else:
        assert not entry['markers']
        reason='Other entry point without changes to the tracked calls'
    changesets.append([c,entry['date'],entry['witness'],path,scope,kind,p,q,sum(inc.values()),sum(dec.values()),
        entry['markers'],' '.join(sorted(related)),reason])
assert len(changesets)==1039
write('Context-Links','commit date witness path scope kind parent_blob blob added removed markers tests disposition',changesets)
write('Build-References','commit path sign count line role',matched)
print(len(changesets),len(matched),len(set(r[-2] for r in matched)),Counter(r[-1] for r in matched))
