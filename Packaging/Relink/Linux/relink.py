"""Recompile just the exercise from a trusted relocated kit; do not run the result."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
import os, re
from relink_common import (APPS, CXX, FACTORY, GUI, abi, abi_headers, abi_layout, capture, check,
                           copyfrom, depfiles, digest, elf, ensure_new, flags, kit_index,
                           put, regular, run, safe, sha)
import argparse

def build(kit,pin,out,subject=None,targets=APPS):
    check(re.fullmatch(r'[0-9a-f]{64}',pin) and ',' not in str(kit) and ':' not in str(kit),'bad manifest or path')
    check(set(targets)<=set(APPS) and len(targets)==len(set(targets))>0,'targets')
    check(not out.resolve().is_relative_to(kit),'kit is read-only')
    check(not any(os.environ.get(key) for key in ('LD_PRELOAD','LD_LIBRARY_PATH','LIBRARY_PATH','CPATH',
          'CPLUS_INCLUDE_PATH','GCC_EXEC_PREFIX','COMPILER_PATH','DEPENDENCIES_OUTPUT')),'uncontrolled compiler paths')
    data=kit_index(kit,pin)
    check(abi()==data['toolchain'],'incompatible system toolchain')
    ensure_new(out)
    exe=ensure_new(out/'bin')
    src=ensure_new(out/'Example')
    for f in FACTORY:
        normal=kit/'Example'/f
        local=regular(subject) if f=='NCoursePulse.h' and subject else normal
        copyfrom(local,src/f,sha(local))
    info=dict(version=data['version'],manifest=pin,targets={},source={k:sha(src/k) for k in FACTORY},
              subjectSha256Lf=digest((src/'NCoursePulse.h').read_bytes().replace(b'\r\n',b'\n')))
    for target in targets:
        spec=data['targets'][target]
        opts=flags(spec,kit/'Include',src)
        check(spec['gui']==(target==GUI) and abi_layout(opts)==spec['layout'],'incompatible C++ data layout')
        targetdir=ensure_new(out/target)
        obj=targetdir/'Factory.o'
        deps=targetdir/'Factory.d'
        rc=run([CXX,*opts,'-MD','-MF',deps,'-c',src/'Factory.cpp','-o',obj],targetdir/'compile.log',targetdir)
        seen=depfiles(deps)
        expected={src/name for name in FACTORY}|{kit/safe(f) for f in spec['headers']}
        userfiles={f for f in seen if not f.is_relative_to('/usr')}
        check(expected==userfiles,'unexpected exercise dependencies')
        check(abi_headers(seen)==(spec['systemHeaders'],spec['systemCount']),'incompatible system headers')
        check(spec['objects'].count('@factory')==1,'one replacement only')
        steps=[]
        for k in spec['objects']:
            if k=='@factory':
                steps.append(obj)
            else:
                check(k in data['files'] and re.fullmatch(r'Objects/\d{4}\.[oa]',k),'unapproved linker input')
                steps.append(kit/k)
        dynamic=[]
        for k in spec['libraries']:
            check('/' not in safe(k) and 'lib/'+k in data['files'] and elf(kit/'lib'/k)['soname']==[k],'soname')
            dynamic.append(kit/'lib'/k)
        img=exe/target
        # Preserve the reviewed ordering of direct and static inputs. Leave out unused DSOs.
        seq=spec['sequence']
        check(seq.count('object')==len(steps) and seq.count('pthread')==1,'incorrect object count')
        check([e for e in seq if e not in ('object','pthread')]==['lib/'+v for v in spec['libraries']],'bad ordering')
        itr=iter(steps)
        arranged=[next(itr) if token=='object' else '-lpthread' if token=='pthread' else kit/token for token in seq]
        path=spec['expected']['runpath']
        check(path in ([],['$ORIGIN/lib']),'unsafe runpath')
        linker=[CXX,'-O3','-DNDEBUG','-Wl,-z,defs','-Wl,-t',*(['-Wl,-rpath,$ORIGIN/lib'] if path else []),
                '-Wl,-rpath-link,'+str(kit/'lib'),*arranged,'-o',img]
        command=run(linker,targetdir/'link.log',targetdir)
        loaded=(targetdir/'link.log').read_text().splitlines()
        check(all(str(x) in loaded for x in set(dynamic)),'link did not consume requested libraries')
        check(not any('libQt' in x and not x.startswith(str(kit/'lib')+'/') for x in loaded),'Qt outside kit')
        observed=elf(img)
        check(set(observed['needed'])==set(spec['expected']['needed']) and
              observed['versions']==spec['expected']['versions'] and observed['runpath']==path,'shared dependency drift')
        exported=capture('/usr/bin/nm','-C','--defined-only',str(img))
        check(len(re.findall(r'^[a-f0-9]+ T LocalCourse::library\(\)$',exported,re.M))==1,'unexpected factory count')
        record=dict(compile=rc,link=command,abiLayout=spec['layout'],factorySha256=sha(obj),binarySha256=sha(img),
                    bytes=img.stat().st_size,headers=len(seen),systemHeaders=spec['systemCount'],
                    privateSources=len(FACTORY),componentHeaders=len(spec['headers']),
                    shared=spec['libraries'],elf=observed,staticArguments=len(steps),singleFactory=True,
                    matchesApprovedImage=(sha(img)==spec['reference']))
        info['targets'][target]=record
        put(targetdir/'checked.json',record)
        print(target,'linked',record['binarySha256'],flush=True)
    check(kit_index(kit,pin)==data,'kit changed while in use')
    check(all(sha(src/k)==v for k,v in info['source'].items()),'source changed while in use')
    put(out/'build.json',info)
    return info

if __name__=='__main__':
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--local-test', action='store_true', required=True)
    p.add_argument('--kit',required=True,type=Path)
    p.add_argument('--sha256',required=True)
    p.add_argument('--out',required=True,type=Path)
    p.add_argument('--subject',type=Path,help='Trusted personal NCoursePulse.h to compile in place of the default')
    p.add_argument('--target',action='append',choices=APPS)
    args=p.parse_args()
    check(sys.platform == 'linux' and sys.flags.isolated and sys.dont_write_bytecode,
          'Use Python 3.10+ on Linux with -I -B')
    check(args.sha256 == '78909082304c40e4de6a9cd6bf616bf2989954881aedc3fa7f6c62c131dd33be',
          'Expected the reviewed local 0.0.0.7 manifest')
    build(args.kit,args.sha256,args.out,args.subject,args.target or APPS)
