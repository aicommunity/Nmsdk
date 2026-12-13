"""Replay b0a31b889c on historical Interface.xml copies with four native readers."""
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
archive=sdk/'.lab/history/Nmsdk.git'
patch='b0a31b889c'
assert '1812624ff7' in sp.check_output(['git','-C',archive,'ls-tree',patch,'Rdk']).decode()
(dest/'config_document.py').write_bytes(show(archive,patch,'Scripts/StructTrain/TimeLearner/config_document.py'))
sys.path.insert(0,str(dest))
import config_document as cd

def walk(node,path=()):
    path+=node.name,
    if node.name.isdigit():yield path
    for child in node.children:yield from walk(child,path)

requests=[]
cases=[]
with (docs/'Legacy-Interface.csv').open(encoding='utf-8-sig') as f:
    files_in=list(csv.DictReader(f))
assert len(files_in)==10
for i,r in enumerate(files_in):
    raw=show('Bin',r['revision'],r['file'])
    try:ET.fromstring(raw)
    except ET.ParseError as error:assert error.position[0]==int(r['line'])
    else:raise AssertionError(r)
    doc=cd.ConfigDocument(raw)
    paths=list(walk(doc.root))
    assert len(paths)*2==int(r['numeric_tags'])
    edits=[]
    for path in paths:
        key=path+('Visible',)
        val=doc.text(key)
        assert val in ('0','1')
        edits.append(cd.TextEdit(key,val,str(1-int(val))))
    edited=doc.edited(edits)
    assert sum(a!=b for a,b in zip(raw,edited,strict=True))==len(edits)
    restored=cd.ConfigDocument(edited).edited([cd.TextEdit(e.path,e.value,e.expected_old) for e in edits])
    assert restored==raw
    for stage,data in [('original',raw),('changed',edited),('restored',restored)]:
        file=dest/f'{i}-{stage}.xml'
        file.write_bytes(data)
        checks=[]
        for e in edits:
            for field in ('Visible','LineWidth','Color'):
                key=e.path[:-1]+(field,)
                expected=e.value if stage=='changed' and field=='Visible' else doc.text(key)
                checks.append(dict(path=key[1:],text=expected))
        requests.append(dict(file=str(file),root=doc.root.name,checks=checks))
        cases.append([r['file'],stage,len(paths),len(checks),hashlib.sha256(data).hexdigest()])
request=dest/'cases.json'
request.write_text(json.dumps(dict(kind='native_config_readback',schema_version=1,cases=requests)),encoding='utf8')
env['TIMELEARNER_CONFIG_READBACK']=str(request)
fixture=show(archive,patch,'Tests/Integration/Libraries/Test_PulseLib_ConfigDialect.cpp').decode()
source='#include "rdk.h"\n'+fixture+'\n#include "Core/Serialize/USerStorageXML.cpp"\n#include "Core/Serialize/UXMLStdSerialize.cpp"\n'
files = ['Core/Serialize/'+name for name in ('USerStorageXML.h','USerStorageXML.cpp','UXMLStdSerialize.h','UXMLStdSerialize.cpp')]
files += ['Core/Utilities/USupport.h','Core/Math/MUXMLSerialize.h']
versions='f0d6078d0a 29a574885d f78abae3af49 1812624ff7'.split()
rows = []
for rev in versions:
    d = dest/rev
    repo = 'Rdk' if rev in versions[:3] else history
    if not d.exists():
        for part in ('Core','Deploy/Include','ThirdParty'):
            shutil.copytree(sdk/'Rdk'/part,d/part,ignore=shutil.ignore_patterns('*.obj','*.exe','*.dll','*.pdb','*.lib'))
    # Freeze the property consumer from the original experiment alongside the XML headers.
    consumer = 'Core/Engine/UProperty.h'
    (d/consumer).write_bytes(show('Rdk','f78abae3af49',consumer))
    digest = hashlib.sha256(source.encode())

    for name in files:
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
        first = sp.run([d/'probe.exe','--gtest_output=xml:first.xml'],cwd=d,env=env,stdout=sp.PIPE,stderr=sp.STDOUT,check=True)
        assert ET.parse(d/'first.xml').find('.//testcase').get('result')=='completed'
        run = sp.run([d/'probe.exe','--gtest_output=xml:result.xml'],cwd=d,env=env,stdout=sp.PIPE,stderr=sp.STDOUT)
        (d/'test.log').write_bytes(run.stdout)
        assert run.returncode in (0,1), (rev,run.returncode)
        tests = ET.parse(d/'result.xml').findall('.//testcase')
        assert len(tests)==1 and tests[0].get('result')=='completed' and run.returncode==0,(rev,run.stdout[:600])
        for case in cases:rows.append([rev,*case,digest.hexdigest(),'pass'])
        print(rev,len(cases),sum(c[3] for c in cases),flush=True)
assert len(rows)==120
with (docs/'Numeric-Tags.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('revision file stage nodes checks file_sha256 inputs_sha256 result'.split())
    writer.writerows(rows)
