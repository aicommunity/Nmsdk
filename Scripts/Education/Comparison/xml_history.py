"""Replay the numerical and fragment probes with each historical XML source set."""
from pathlib import Path
import csv,hashlib,os,re,shutil,subprocess as sp,sys
import xml.etree.ElementTree as ET

sdk=Path.cwd()
lab=sdk/'.lab'
build=lab/'b'
work=lab/'xml-variants'
work.mkdir(exist_ok=True)
out=sdk/'Docs/Audit/Branch-History'
db=lab/'history/Rdk.git'
suite='Tests/Unit/Engine/UProperty/Test_MatrixNodeTextFormat.cpp'
files=['Core/Serialize/'+f for f in ('USerStorageXML.h','USerStorageXML.cpp','UXMLStdSerialize.h','UXMLStdSerialize.cpp')]
files+=['Core/Utilities/USupport.h','Core/Math/MUXMLSerialize.h','Core/Engine/UProperty.h']
def blob(repo,rev,f):
    return sp.check_output(['git','-C',repo,'--no-lazy-fetch','show',rev+':'+f])
def digest(data):
    return hashlib.sha256(data).hexdigest()
def write(name,header,rows,prefix="XML"):
    with (out/(prefix+'-'+name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([header.split(),*rows])

def probe():
    test=(sdk/'Rdk'/suite).read_text(encoding='utf-8')
    test=test.replace('#include "../../../../Core/Engine/UEngine.h"', '')
    historical=blob(db,'8ebf64dd39',suite).decode('utf-8')
    code=test[:test.index('TEST(MatrixNodeTextFormat, ReshapeCableGridInPlace)')]
    code=re.sub(r'TEST\(NumericXml, WholeTokensOnly\).*?\n}', '',code,flags=re.S)
    code=re.sub(r'TEST\(MatrixNodeTextFormat, NormalizeMatrixPropertyTextStripsLegacyArtifacts\).*?\n}', '',code,flags=re.S)
    code+=historical[historical.index('TEST(XmlTextEncoding'):historical.index('namespace {')]
    code+=test[test.index('TEST(XmlFragment,'):]
    code+=(sdk/'Scripts/Education/Comparison/xml_precision.inc').read_text(encoding='utf-8')
    code+='\n#include "Core/Serialize/USerStorageXML.cpp"\n#include "Core/Serialize/UXMLStdSerialize.cpp"\n'
    return code.encode('utf-8')

def run(cases=None, code=None, prefix="XML", work=work, prepare=None):
    lines=sp.check_output(['ninja','-C',build,'-t','commands','Test_MatrixNodeTextFormat']).decode().splitlines()
    compile=next(l for l in lines if l.endswith('Test_MatrixNodeTextFormat.cpp')).split(' /showIncludes')[0]
    link=lines[-1].split(' --manifests  -- ')[1].split(' && ')[0]
    if cases is None:
        code=probe()
        cases=['ec9047ebd7','f0d6078d0a','29a574885d']
        for sha in ['8ebf64dd39','cb6fe50da9','561986e9f3','2732a08a83','1ae99fef95','1baf0a7956','da4f2b9ef6']:
            for ref in [sha+'^',sha]:
                key=sp.check_output(['git','-C',db,'rev-parse',ref]).decode().strip()[:10]
                if key not in cases:cases.append(key)
        cases.insert(0,'selected')
    results=[]
    sources=[]
    env=dict(os.environ)
    env['PATH']=str(build/'runtime/Release')+os.pathsep+str(lab/'sandbox/Bin/Platform/Win')+os.pathsep+env['PATH']
    lib=build/'lib/Release/rdk.static.qt.lib'
    library=digest(lib.read_bytes())
    for key in cases:
        p=work/key
        repo=sdk/'Rdk' if key in ['ec9047ebd7','selected'] else db
        body=[(repo/f).read_bytes() if key=='selected' else blob(repo,key,f) for f in files]
        source=prepare(key,code) if prepare else code
        ident=digest(source+compile.encode()+link.encode()+library.encode()+b''.join(body))
        for f,b in zip(files,body):sources.append([key,f,digest(b),digest(source),library])
        result=p/'results.xml'
        stamp=p/'tested.txt'
        if not (result.exists() and stamp.exists() and stamp.read_text()==ident):
            for part in ('Core','Deploy/Include','ThirdParty'):
                shutil.copytree(sdk/'Rdk'/part,p/part,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.obj','*.exe','*.dll','*.pdb','*.lib'))
            for f,b in zip(files,body):(p/f).write_bytes(b)
            (p/'check.cpp').write_bytes(source)
            c=compile.replace(str(sdk/'Rdk'),str(p))
            c=c.replace('/TP','/TP -I'+str(p/'Deploy/Include')+' -I'+str(p/'Core'))
            c+=' /showIncludes /Fo'+str(p/'check.obj')+' /c '+str(p/'check.cpp')
            l=re.sub(r'\S+Test_MatrixNodeTextFormat\.cpp\.obj',lambda _:str(p/'check.obj'),link)
            l=re.sub(r'/(out|pdb|implib):\S+',lambda m:'/'+m[1]+':'+str(p/'check')+'.'+dict(out='exe',pdb='pdb',implib='lib')[m[1]],l)
            for tool,line in [('cl',c),('link',l)]:
                rsp=p/(tool+'.rsp')
                rsp.write_text(line[line.index(' '):],encoding='utf-8')
                with (p/(tool+'.log')).open('wb') as log:
                    sp.run([tool,'@'+str(rsp)],cwd=build,stdout=log,stderr=sp.STDOUT,check=True)
            log=(p/'cl.log').read_bytes().lower().replace(b'/',b'\\')
            paths={os.path.normpath(line[line.index(b'c:'):]) for line in log.splitlines() if b'c:' in line}
            for f in files:
                assert str(p/f).lower().encode() in paths,(key,f)
            with (p/'run.log').open('wb') as log:
                trial=sp.run([p/'check.exe','--gtest_output=xml:'+str(result)],cwd=p,env=env,stdout=log,stderr=sp.STDOUT)
            assert trial.returncode in (0,1),(key,trial.returncode)
            stamp.write_text(ident)
        tests=ET.parse(result).findall('.//testcase')
        for t in tests:
            assert t.get('status')=='run' and t.find('skipped') is None
            results.append([key,t.get('classname'),t.get('name'),'pass' if t.find('failure') is None else 'fail'])
        print(key,len(tests),sum(t.find('failure') is None for t in tests),flush=True)
        if 'first' in sys.argv:return
    assert len({tuple((r[1],r[2]) for r in results if r[0]==key) for key in cases})==1
    assert all(r[-1]=='pass' for r in results if r[0]=='selected')
    write('Sources','version path sha256 tests_sha256 library_sha256',sources,prefix)
    write('Results','version suite test result',results,prefix)

if __name__=='__main__':run()
