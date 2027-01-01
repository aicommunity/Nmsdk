"""Shared file and tool checks. Keep release-specific trust pins outside the kit."""
from pathlib import Path
import hashlib, json, os, re, shlex, shutil, subprocess, sys, time

CONSOLE='NeuroModelerConsole'
PROBE='PublicRegistryProbe'
GUI='NeuroModeler'
APPS=(CONSOLE,PROBE,GUI)
EXAMPLE=('Model_00.xml','Parameters_00.xml','project.ini','Interface.xml','README.md')
COURSE='Developer/PulseExample/'
FACTORY=('Factory.h','Factory.cpp','NCoursePulse.h','PulseShape.h','DeveloperLibrary.h')
ASSETS=('Bin/ClDesc/PulseLibrary/Naming.json','Bin/Help/ru/components/ComponentGuide.json',
        'Bin/Help/ru/components/properties.json','App/ResearchPortal/web/components.js')
SYSTEM={'libc.so.6','libm.so.6','ld-linux-x86-64.so.2','libgcc_s.so.1','libstdc++.so.6','libpthread.so.0'}
DEPS=Path('/usr/lib/x86_64-linux-gnu')
CXX='/usr/bin/c++'
def check(condition,message):
    if not condition:raise RuntimeError(message)
def digest(b):
    return hashlib.sha256(b).hexdigest()
def sha(path):
    d=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''):d.update(chunk)
    return d.hexdigest()
def canonical(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def get(path):
    return json.loads(path.read_bytes())
def put(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(canonical(obj))
def safe(name):
    check(re.fullmatch(r'[A-Za-z0-9._+/-]+',name) and len(name)<220 and
          all(k not in ('','.','..') for k in name.split('/')),'relative name')
    return name
def regular(p):
    check(p.is_absolute() and p.is_file() and p.resolve()==p,'nonregular input')
    return p
def directory(p):
    check(p.is_absolute() and p.is_dir() and p.resolve()==p,'nonlocal directory')
    return p
def ensure_new(p):
    check(p.is_absolute() and not p.exists() and p.resolve()==p and p.parent.is_dir(),'output must be new')
    p.mkdir(mode=0o700)
    return directory(p)
def copyfrom(path,other,expect):
    regular(path)
    other.parent.mkdir(parents=True,exist_ok=True)
    with path.open('rb') as src,other.open('xb') as dst:shutil.copyfileobj(src,dst)
    check(sha(other)==expect==sha(path),'file changed')
    return other
def depfiles(f):
    words=shlex.split(f.read_text().replace('\\\n',' '))
    check(words and words[0].endswith(':'),'dependency grammar')
    return {regular(Path(os.path.normpath(t))) for t in words[1:]}
def files(folder):
    result={}
    for f in sorted(folder.rglob('*')):
        check(not f.is_symlink(),'symlink in kit')
        if f.is_dir():continue
        rel=safe(f.relative_to(folder).as_posix())
        if rel!='manifest.json':result[rel]=[regular(f).stat().st_size,sha(f)]
    return result
def kit_index(folder,pin):
    directory(folder)
    m=regular(folder/'manifest.json')
    check(sha(m)==pin,'approval changed')
    index=get(m)
    check(index['schema']==1 and index['target']=='linux-x64-qt6' and index['files']==files(folder),'kit files changed')
    return index
def capture(*cmd):
    return subprocess.check_output(cmd,text=True,stderr=subprocess.STDOUT,timeout=45)
def elf(path):
    text=capture('/usr/bin/readelf','-W','-h','-d','-V',str(regular(path)))
    check('ELF64' in text and 'X86-64' in text and 'little endian' in text,'wrong ELF')
    needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',text)
    check(len(needed)==len(set(needed)) and all('/' not in safe(k) for k in needed),'invalid libraries')
    versions=sorted(set(re.findall(r'Name: ([A-Za-z0-9._]+)\s',text.split('Version needs section')[-1])))
    names=re.findall(r'\(SONAME\).*?\[(.*?)\]',text)
    paths=re.findall(r'\((?:RUNPATH|RPATH)\).*?\[(.*?)\]',text)
    return dict(needed=needed,versions=versions,soname=names,runpath=paths)
def abi():
    cxx=capture(CXX,'-dumpfullversion').strip()
    target=capture(CXX,'-dumpmachine').strip()
    definitions=subprocess.check_output([CXX,'-std=gnu++20','-fPIC','-dM','-E','-x','c++','-'],
                  input='#include <bits/c++config.h>\n',text=True,timeout=20)
    keep=('__cplusplus','__GXX_ABI_VERSION','__SIZEOF_POINTER__','_GLIBCXX_RELEASE',
          '__GLIBCXX__','_GLIBCXX_USE_CXX11_ABI','__BYTE_ORDER__','__EXCEPTIONS','__GXX_RTTI')
    macros={k:re.search('^#define '+re.escape(k)+r' (.+)$',definitions,re.M).group(1) for k in keep}
    pin={n:sha(Path(capture(CXX,'-print-file-name='+n).strip()).resolve()) for n in ('libstdc++.so','libgcc.a')}
    pin.update(gcc=sha(Path(CXX).resolve()),ld=sha(Path('/usr/bin/ld').resolve()))
    return dict(cxx=cxx,target=target,macros=macros,tools=pin,libc=os.confstr('CS_GNU_LIBC_VERSION'),
                linker=capture('/usr/bin/ld','--version').splitlines()[0])
def run(argv,log,cwd,env=None,expected=0):
    start=time.monotonic()
    with log.open('xb') as f:
        with subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT) as p:
            try:code=p.wait(timeout=150)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                raise
    seconds=round(time.monotonic()-start,3)
    print(log.name,code,seconds,flush=True)
    check(code==expected,'unexpected exit in '+log.name)
    return dict(exit=code,pid=p.pid,logSha256=sha(log),seconds=seconds)
def flags(spec,inc,exercise):
    defs=spec['defines']
    check(all(re.fullmatch(r'-D[A-Za-z_][A-Za-z0-9_]*(=[A-Za-z0-9_.]*)?',x) for x in defs),'definition')
    check({'-DNMSDK_PUBLIC_PROFILE=1','-DNMSDK_DEVELOPER_EXAMPLE'}<=set(defs),'profile disabled')
    return [*defs,'-O3','-DNDEBUG','-std=gnu++20','-fPIC',
        *(['-include',str(inc/'App/NeuroModeler/NeuroModelerAppDefs.h')] if spec['gui'] else []),
        '-I'+str(exercise),*['-I'+str(inc/'Rdk'/k) for k in ('Deploy/Include','Core','ThirdParty')]]
def abi_layout(opts):
    # Compile a data-only description. The program itself is never executed.
    types=['RDK::ULibrary','RDK::UNet','std::string','std::vector<RDK::ULibrary*>','NMSDK::DeveloperLibrary']
    text='#include "DeveloperLibrary.h"\nextern "C" {\n'
    for i,typ in enumerate(types):
        for op in ('alignof','sizeof'):
            text+=f'char nm_abi_{i}_{op}[{op}({typ})];\n'
    text+='}\n'
    import tempfile
    with tempfile.TemporaryDirectory() as work:
        dest=Path(work)/'layout.o'
        subprocess.run([CXX,*opts,'-x','c++','-c','-','-o',str(dest)],input=text.encode(),check=True,timeout=60)
        syms=capture('/usr/bin/nm','-S','--defined-only',str(dest))
    seen={}
    for width,i,op in re.findall(r'^[a-f0-9]+ ([a-f0-9]+) B nm_abi_(\d+)_(alignof|sizeof)$',syms,re.M):
        seen.setdefault(types[int(i)],{})[op]=int(width,16)
    check(len(seen)==len(types) and all(len(g)==2 for g in seen.values()),'ABI measurement')
    return seen
def abi_headers(fileset):
    needed=sorted({x for x in fileset if x.is_relative_to('/usr')})
    check(all(not re.search(r'/qt[56]?/',str(path),re.I) for path in needed),'Qt header needed')
    return digest(canonical([[str(p),sha(p)] for p in needed])),len(needed)
