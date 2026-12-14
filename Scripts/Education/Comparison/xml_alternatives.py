"""Run a common XML test suite with isolated historical Rdk serialization sources."""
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

source = show('Rdk','a6498b7c2e','Tests/Unit/Engine/UProperty/Test_MatrixNodeTextFormat.cpp').decode()
source = re.sub(r'TEST\(NumericXml, WholeTokensOnly\).*?\n}', '',source,flags=re.S)
source += '\n#include "Core/Serialize/USerStorageXML.cpp"\n#include "Core/Serialize/UXMLStdSerialize.cpp"\n'
history_tests = show(history,'2732a08a83','Tests/Unit/Engine/UProperty/Test_MatrixNodeTextFormat.cpp').decode()
source = history_tests.split('TEST(MatrixNodeTextFormat, NormalizeMatrixPropertyText')[0] + source[source.index('#include <clocale>'):]
assert source.count('TEST(')==14
files = ['Core/Serialize/'+name for name in ('USerStorageXML.h','USerStorageXML.cpp','UXMLStdSerialize.h','UXMLStdSerialize.cpp')]
files += ['Core/Utilities/USupport.h','Core/Math/MUXMLSerialize.h']
versions = 'f0d6078d0a 29a574885d f78abae3af49 26129caa57 1baf0a7956 561986e9f3 2732a08a83 1ae99fef95 cb6fe50da9 8ebf64dd39 da4f2b9ef6 99c58b01bb'.split()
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
    extra = ['Core/Serialize/UPortableXmlType.'+ext for ext in ('h','cpp')] if rev=='26129caa57' else []
    for name in files + extra:
        data = show(repo,rev,name)
        (d/name).write_bytes(data)
        digest.update(hashlib.sha256(data).digest())
    (d/'check.cpp').write_bytes(source.encode() + (b'\n#include "Core/Serialize/UPortableXmlType.cpp"\n' if extra else b''))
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
        run = sp.run([d/'probe.exe','--gtest_output=xml:result.xml'],cwd=d,env=env,stdout=sp.PIPE,stderr=sp.STDOUT)
        (d/'test.log').write_bytes(run.stdout)
        assert run.returncode in (0,1), (rev,run.returncode)
        cases = ET.parse(d/'result.xml').findall('.//testcase')
        assert len(cases)==14 and all(t.get('result')=='completed' for t in cases)
        for t in cases:
            rows.append([rev,digest.hexdigest(),t.get('classname'),t.get('name'),'pass' if t.find('failure') is None else 'fail'])
        print(rev,sum(r[-1]=='pass' for r in rows[-14:]),flush=True)
assert len(rows)==14*len(versions)
with (docs/'XML-Alternatives.csv').open('w',encoding='utf8',newline='') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('revision inputs_sha256 suite test result'.split())
    writer.writerows(rows)
