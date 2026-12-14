"""Direct archival comparator calls, plus a separate serialization control."""
from pathlib import Path
import csv
import hashlib
import os
import re
import shutil
import subprocess as sp
import sys
import xml.etree.ElementTree as ET

sdk = Path.cwd()
build = sdk/'.lab/b'
history = sdk/'.lab/history/Rdk.git'
docs = sdk/'Docs/Audit/Branch-History'
dest = Path(sys.argv[1]).resolve()
dest.mkdir()
ninja = shutil.which('ninja') or 'C:/Program Files/Microsoft Visual Studio/18/Community/Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe'
commands = sp.check_output([ninja,'-C',build,'-t','commands','Test_MatrixNodeTextFormat']).decode().splitlines()
compile_args = next(l for l in commands if l.endswith('Test_MatrixNodeTextFormat.cpp')).split(' /showIncludes')[0]
link = commands[-1].split(' --manifests  -- ')[1].split(' && ')[0]
runtime = [str(sdk/'.lab/sandbox/Bin/Platform/Win'), str(sdk/'.lab/qt/bin')]
runtime.extend(str(Path(p).parent.parent/'bin') for p in link.split() if p.endswith('.lib') and Path(p).is_absolute())
env = dict(os.environ, PATH=os.pathsep.join([*dict.fromkeys(runtime),os.environ['PATH']]))

def show(repo, rev, path):
    return sp.check_output(['git','--no-lazy-fetch','-C',repo,'show',rev+':'+path])

import json
from xml.sax.saxutils import quoteattr
cases=[]
def add(key,left,right,value='1',domain='none',attr='Type',other=None):
    def xml(t,v):return '<Root><Item '+attr+'='+quoteattr(t)+'>'+v+'</Item><Tail>9</Tail></Root>'
    cases.append((key,left,right,value,domain,attr,xml(left,value),xml(right,other or value)))
for attr in ['Type','elemType','elemVecType','Label']:
    add('scalar_'+attr,'d','double','1e-9',attr=attr)
add('value','d','double','1e-9',other='0.000000001')
add('sign','i','unsigned int')
add('unknown','TestClass','TestClass')
add('unknown_other','TestClass','Other')
add('matrix','N3RDK8MDMatrixIdEE','RDK::MDMatrix<double>')
add('vector','N3RDK7MVectorIdEE','RDK::MVector<double>')
add('kind','N3RDK7MVectorIdEE','RDK::MDMatrix<double>')
add('array','A3_i','int [3]')
add('extent','A3_i','int [4]')
add('nominal','i','long long')
for domain,left,right,bits in [('signed','a','int',8),('signed','s','long long',16),
                                ('signed','i','long long',32),('unsigned','h','unsigned int',8),
                                ('unsigned','t','unsigned long long',16),('unsigned','m','unsigned long long',32),
                                ('signed','i','int',32),('unsigned','j','unsigned int',32),
                                ('signed','x','long long',64),('unsigned','y','unsigned long long',64)]:
    lo,hi=(-(1<<(bits-1)),(1<<(bits-1))-1) if domain=='signed' else (0,(1<<bits)-1)
    for v in [lo-1,lo,hi,hi+1,'1.0','1x']:
        add(f'{left}_{right}_{bits}_{v}',left,right,str(v),domain)
add('wrong_path','i','long long','7','other')
add('wrong_sign','i','unsigned int','7','unsigned')
assert len(set(r[0] for r in cases))==len(cases)
stub=r'''
#include <gtest/gtest.h>
#include "rdk.h"
#include <fstream>
#include "Core/Serialize/USerStorageXML.cpp"
#include "Core/Serialize/UXMLStdSerialize.cpp"
using namespace RDK;
TEST(Comparison, ReadOnly) {
 std::ofstream out("observed.txt");
 auto check=[&](std::string first,std::string second,std::string domain,std::string attr){
  USerStorageXML a,b;
  ASSERT_TRUE(a.Load(first,"Root"));
  ASSERT_TRUE(b.Load(second,"Root"));
  ASSERT_TRUE(a.SelectNode("Item"));
  ASSERT_TRUE(b.SelectNode("Tail"));
  std::string x,y,u,v;
  ASSERT_TRUE(a.Save(x));
  ASSERT_TRUE(b.Save(y));
  int nominal=-1,contract=-1;
  COMPARE
  ASSERT_EQ(a.GetNodeName(),"Item");
  ASSERT_EQ(b.GetNodeName(),"Tail");
  ASSERT_TRUE(a.Save(u));
  ASSERT_TRUE(b.Save(v));
  ASSERT_EQ(x,u);ASSERT_EQ(y,v);
  for(auto pair:{std::make_pair(&a,x),std::make_pair(&b,y)}){
   USerStorageXML c;
   ASSERT_TRUE(c.Load(pair.second,"Root"));
   pair.first->SelectRoot();
   ASSERT_TRUE(pair.first->SelectNode("Item"));
   ASSERT_TRUE(c.SelectNode("Item"));
   ASSERT_EQ(c.GetNodeAttribute(attr),pair.first->GetNodeAttribute(attr));
   ASSERT_EQ(c.GetNodeText(),pair.first->GetNodeText());
  }
  a.SelectRoot();
  out<<nominal<<" "<<contract<<" "<<a.ReadInteger("Item",17)<<" "<<a.ReadUnsigned("Item",17u)<<"\n";
 };
 CALLS
}
'''
nominal='nominal=a.SamePortableSerialization(b); ASSERT_EQ(nominal,b.SamePortableSerialization(a));'
contract=r'''
 if(domain!="none"){
  USerStorageXML::PortableIntegralFields fields;
  fields[{"Root",domain=="other"?"Tail":"Item"}]=domain=="unsigned"?UXmlIntegralDomain::UnsignedValue:UXmlIntegralDomain::SignedValue;
  contract=a.SamePortableSerialization(b,fields);
  ASSERT_EQ(contract,b.SamePortableSerialization(a,fields));
 }
'''
calls='\n'.join('check('+','.join(map(json.dumps,[x,y,domain,attr]))+');' for _,_,_,_,domain,attr,x,y in cases)
files = ['Core/Serialize/'+name for name in ('USerStorageXML.h','USerStorageXML.cpp','UXMLStdSerialize.h','UXMLStdSerialize.cpp')]
files += ['Core/Utilities/USupport.h','Core/Math/MUXMLSerialize.h']
versions='f0d6078d0a 29a574885d f78abae3af49 99c58b01bb 26129caa57'.split()
rows = []
for rev in versions:
    d = dest/rev
    repo = 'Rdk' if rev in versions[:3] else history
    if not d.exists():
        for part in ('Core','Deploy/Include','ThirdParty'):
            shutil.copytree(sdk/'Rdk'/part,d/part,ignore=shutil.ignore_patterns('*.obj','*.exe','*.dll','*.pdb','*.lib'))
    structured=rev=='26129caa57'
    compare=nominal if rev in versions[3:] else ''
    source=stub.replace('CALLS',calls).replace('COMPARE',compare+(contract if structured else ''))
    if structured:source+='\n#include "Core/Serialize/UPortableXmlType.cpp"\n'
    # Freeze the property consumer from the original experiment alongside the XML headers.
    consumer = 'Core/Engine/UProperty.h'
    (d/consumer).write_bytes(show('Rdk','f78abae3af49',consumer))
    digest = hashlib.sha256(source.encode())

    for name in files+(['Core/Serialize/UPortableXmlType.'+e for e in ['h','cpp']] if structured else []):
        data = show(repo,rev,name)
        (d/name).write_bytes(data)
        digest.update(hashlib.sha256(data).digest())
    (d/'check.cpp').write_bytes(source.encode())
    c = compile_args.replace(str(sdk/'Rdk'),str(d)).replace('/TP','/TP -I'+str(d/'Deploy/Include')+' -I'+str(d/'Core'))
    c += ' /Fo'+str(d/'check.obj')+' /c '+str(d/'check.cpp')
    l = re.sub(r'\S+Test_MatrixNodeTextFormat\.cpp\.obj',lambda _:str(d/'check.obj'),link)
    l = re.sub(r'/(out|pdb|implib):\S+',lambda m:'/'+m[1]+':'+str(d/'probe')+'.'+dict(out='exe',pdb='pdb',implib='lib')[m[1]],l)
    for tool, args in [('cl',c),('link',l)]:
        rsp = d/(tool+'.rsp')
        rsp.write_text(args[args.index(' '):],encoding='utf8')
        result = sp.run([tool,'@'+str(rsp)],cwd=build,stdout=sp.PIPE,stderr=sp.STDOUT)
        (d/(tool+'.log')).write_bytes(result.stdout)
        if result.returncode:
            print(rev,tool,result.stdout.decode('ascii','replace')[:330],flush=True)
            break
    else:
        def replay():
            p=sp.run([d/'probe.exe'],cwd=d,env=env,stdout=sp.PIPE,stderr=sp.STDOUT)
            assert p.returncode==0,(rev,p.stdout[:550])
            return (d/'observed.txt').read_bytes()
        data=replay()
        assert replay()==data
        for case,line in zip(cases,data.splitlines(),strict=True):
            flags=['NA' if s==b'-1' else int(s) for s in line.split()[:2]]+list(map(int,line.split()[2:]))
            rows.append([rev,*case[:6],*flags,digest.hexdigest(),'pass'])
        print(rev,len(cases),flush=True)
assert len(rows)==len(cases)*len(versions)
with (docs/'Portable-Compare.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('revision scenario left right text domain attribute nominal contract read_int read_unsigned inputs_sha256 roundtrip'.split())
    writer.writerows(rows)
