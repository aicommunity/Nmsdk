"""Build the same XML probes against four isolated source overlays, on the same ABI."""
from pathlib import Path
import shutil,subprocess,re,sys
from history import git,lab
sdk=Path.cwd()
build=sdk/'.lab/b'
ninja=Path('C:/Program Files/Microsoft Visual Studio/18/Community/Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe')
lines=subprocess.check_output([ninja,'-C',build,'-t','commands','Test_MatrixNodeTextFormat']).decode().splitlines()
compile=next(l for l in lines if l.endswith('Test_MatrixNodeTextFormat.cpp')).split(' /showIncludes')[0]
link=lines[-1].split(' --manifests  -- ')[1].split(' && ')[0]
source=Path('Rdk/Tests/Unit/Engine/UProperty/Test_MatrixNodeTextFormat.cpp').read_text(encoding='utf-8')
source=re.sub('TEST\\(NumericXml, WholeTokensOnly\\).*?\\n}', '',source,flags=re.S)
source=source.replace('    std::vector<int> v{9};','    std::vector<int> v{9};')
# Negative vector size can raise a length error in old versions. GoogleTest records that failure.
for label,rev in [('base','f0d6078d0a'),('parallel','561986e9f3'),('current','29a574885d'),('selected','')]:
    p=lab/label
    for part in ('Core','Deploy/Include','ThirdParty'):
        if (p/part).exists():continue
        shutil.copytree(Path('Rdk')/part,p/part,dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.obj','*.exe','*.dll','*.pdb','*.lib'))
    if rev:
        for f in ['Core/Serialize/USerStorageXML.h','Core/Serialize/USerStorageXML.cpp','Core/Serialize/UXMLStdSerialize.h','Core/Serialize/UXMLStdSerialize.cpp','Core/Utilities/USupport.h','Core/Math/MUXMLSerialize.h','Core/Application/UEngineControlThread.cpp']:
            (p/f).write_bytes(subprocess.check_output(['git','-C',str(lab/'Rdk.git'),'--no-lazy-fetch','show',rev+':'+f]))
    (p/'check.cpp').write_text(source+'\n#include "Core/Serialize/USerStorageXML.cpp"\n#include "Core/Serialize/UXMLStdSerialize.cpp"\n',encoding='utf-8')
    path=str(p.resolve())
    c=compile.replace(str(sdk/'Rdk'),path)
    c=c.replace('/TP','/TP -I'+path+'\\Deploy\\Include -I'+path+'\\Core')
    args=c+' /Fo'+path+'\\check.obj /c '+path+'\\check.cpp'
    target=str((sdk/'.lab/sandbox/Bin/Platform/Win')/('XML-'+label))
    l=re.sub(r'\S+Test_MatrixNodeTextFormat\.cpp\.obj',lambda _:path+'\\check.obj',link)
    l=re.sub(r'/(out|pdb|implib):\S+',lambda m:'/'+m[1]+':'+target+'.'+dict(out='exe',pdb='pdb',implib='lib')[m[1]],l)
    (p/'compile.rsp').write_text(args[args.index(' '):],encoding='utf8')
    (p/'link.rsp').write_text(l[l.index(' '):],encoding='utf8')
    if 'build' in sys.argv:
        for tool,parameters in [('cl','compile'),('link','link')]:
            with (p/(parameters+'.log')).open('wb') as out:
                subprocess.run([tool,'@'+path+'\\'+parameters+'.rsp'],cwd=build,stdout=out,stderr=subprocess.STDOUT,check=True)
    print(label,flush=True)
