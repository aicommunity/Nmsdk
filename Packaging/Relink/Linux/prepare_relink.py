"""Producer for a Linux exercise kit. Requires a reviewed, completed PUBLIC_PROFILE build."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent.resolve()))
import os, shlex
from collections import Counter
from relink_common import (APPS, ASSETS, CONSOLE, COURSE, CXX, EXAMPLE, FACTORY, GUI, PROBE, SYSTEM,
                           abi, abi_headers, abi_layout, canonical, check, copyfrom, depfiles,
                           digest, directory, elf, ensure_new, files, flags, get, kit_index,
                           put, regular, safe, sha)
import argparse,runpy,zipfile

PLATFORM='Bin/Platform/Developer-Linux/'
def validate_layout(path,pin,version,approval):
    check(sha(regular(path))==pin,'layout digest')
    layout=get(path)
    check(layout['schema']==1 and layout['target']==approval['target']=='linux-x64-qt6' and
          layout['qt']==approval['qt'] and layout['version']==version,'wrong release')
    return layout
def synthesize(a):
    s=directory(a.source); c=directory(a.build)
    check(a.local_test and sys.platform == 'linux' and sys.flags.isolated and sys.dont_write_bytecode,
          'Use Python 3.10+ on Linux with -I -B and --local-test')
    check(sha(regular(a.approval)) == 'f68b7caffc436da60924d6ca868850ec825c096e3dc98180923b41c225e579ad',
          'Expected the reviewed Approval07.json')
    for dst in (a.output, a.report):
        check(dst.is_absolute() and not dst.exists() and dst.resolve() == dst and dst.parent.is_dir()
              and not any(dst.is_relative_to(p) for p in (s, c)), 'select a new separate destination')
    check(a.report != a.output, 'select a separate producer report')
    pins=get(a.approval)
    current=validate_layout(a.layout,pins['releaseLayout'],pins['version'],pins)
    runtime=validate_layout(a.runtime_layout,pins['layout'],pins['runtimeVersion'],pins)
    libprefix=PLATFORM+'lib/'
    def libraries(report):
        return {k[len(libprefix):]:v for k,v in report['files'].items() if k.startswith(libprefix)}
    libs=libraries(current)
    check(libs==libraries(runtime) and len(libs)>0,'incompatible dependency set')
    check(sha(regular(a.runtime_zip))==pins['developer']==runtime['parts']['developer']['sha256'],'runtime archive')
    policy=s/'Scripts/Distribution/public_inputs.json'
    program=policy.parent/'public_profile.py'
    check(sha(regular(policy))==pins['profile'] and sha(regular(program))==pins['policyCode'],'profile changed')
    pub=runpy.run_path(str(program),run_name='public_checks')
    rules=pub['read_policy']()
    read=lambda p:pub['verified_file'](s,p).read_bytes()
    protected=pub['check_guards'](rules,read)
    pub['check_units'](rules,read,protected,True)
    check(pins['reference']==current['files']['Bin/Platform/Linux/'+CONSOLE]['sha256'],'ordinary reference')
    prefix=s/COURSE
    assets=c/'Public/Assets'
    collected={}; unique={}
    def track(src,rel,pin=None):
        data=sha(regular(src))
        check(pin is None or pin==data,'file differs from release '+rel)
        check(rel not in collected or collected[rel]==(src,data),'name collision')
        if rel not in collected:
            pub['binary'](src,protected)
            collected[safe(rel)]=(src,data)
        return rel
    for name in FACTORY:
        track(prefix/name,'Example/'+name,current['files'][COURSE+name]['sha256'])
    for name in EXAMPLE:
        k=COURSE+'Example01/'+name
        track(assets/k,'Example01/'+name,current['files'][k]['sha256'])
    for name in ASSETS:
        f=assets/name
        check(pub['content_id'](name,regular(f).read_bytes())==rules['assets'][name],'public assets')
        track(f,'Assets/'+name)
    appdefs='App/NeuroModeler/NeuroModelerAppDefs.h'
    metadata=dict(schema=1,version=current['version'],target=current['target'],qt=current['qt'],profile=pins['profile'],
                  layout=pins['releaseLayout'],toolchain=abi(),targets={})
    names=set()
    for app in APPS:
        proof=pins['applications'][app]
        main=c if app==PROBE else c/'App'/app
        unit=main/'CMakeFiles'/(app+'.dir')
        source=unit/'flags.make'
        command=unit/'link.txt'
        check(sha(regular(source))==proof['flags'] and sha(regular(command))==proof['link'],'unauthorized build inputs')
        exe=c/('public-tests/Release' if app==PROBE else 'runtime/Release')/app
        check(sha(regular(exe))==proof['reference'],'incorrect producer')
        if app!=PROBE:
            check(proof['reference']==current['files'][PLATFORM+app]['sha256'],'incorrect release')
        bindings=elf(exe)
        so=[x for x in bindings['needed'] if x not in SYSTEM]
        check(all(x in libs for x in so),'runtime closure')
        values={key:shlex.split(value) for key,value in
                (line.split(' = ',1) for line in source.read_text().splitlines() if line.startswith('CXX_') and ' = ' in line)}
        expected=['-O3','-DNDEBUG','-std=gnu++20']+(['-include',str(s/appdefs)] if app==GUI else [])+['-fPIC']
        check(values['CXX_FLAGS']==expected,'unsupported flags')
        defs=[d for d in values['CXX_DEFINES'] if not d.startswith(('-DQT_TESTCASE_SOURCEDIR=','-DQT_TESTCASE_BUILDDIR='))]
        words=shlex.split(command.read_text())
        check(words[:3]==[CXX,'-O3','-DNDEBUG'] and words.count('-o')==1,'unsupported link driver')
        objects=[]; sequence=[]
        registration=0
        marker=None
        for word in words[3:]:
            if not word.endswith(('.o','.a')):
                if word=='-lpthread':sequence.append('pthread')
                elif word.startswith('/') and '.so' in Path(word).name:
                    leaf=Path(word).name
                    core=leaf.split('.so',1)[0]
                    exact=[n for n in so if n.split('.so',1)[0]==core]
                    if exact:
                        check(len(exact)==1,'ambiguous SONAME')
                        sequence.append('lib/'+exact[0])
                continue
            sequence.append('object')
            f=regular(Path(os.path.normpath(main/word)))
            check(f.is_relative_to(c),'foreign input')
            if f.name=='Factory.cpp.o':
                check(f.is_relative_to(unit) and marker is None,'duplicate factory')
                marker=f
                objects.append('@factory')
                continue
            if f.name=='Libraries.cpp.o':registration+=1
            if f not in unique:
                with f.open('rb') as stream:
                    head=stream.read(8)
                check((head.startswith(b'\x7fELF') if f.suffix=='.o' else head==b'!<arch>\n'),'invalid object or thin archive')
                unique[f]=track(f,'Objects/'+f'{len(unique):04d}'+f.suffix)
            objects.append(unique[f])
        check(marker is not None and registration==1,'registration')
        dep=marker.with_suffix('.o.d')
        check(sha(regular(dep))==proof['dependencies'],'factory dependency file')
        deps=depfiles(dep)
        check({p for p in deps if p.is_relative_to(prefix)}=={prefix/k for k in FACTORY},'exercise scope')
        selected=set()
        for f in deps:
            if f.is_relative_to('/usr') or f.is_relative_to(prefix):continue
            check(f.is_relative_to(s/'Rdk') or (app==GUI and f==s/appdefs),'unexpected SDK source dependency')
            rel='Include/'+f.relative_to(s).as_posix()
            selected.add(track(f,rel));names.add(rel)
        sysHash,sysCount=abi_headers(deps)
        check([x[4:] for x in sequence if x.startswith('lib/')]==so,'unexpected library order')
        check(sequence.count('object')==len(objects) and sequence.count('pthread')==1,'link order')
        spec=dict(gui=app==GUI,defines=defs,objects=objects,sequence=sequence,libraries=so,expected=bindings,headers=sorted(selected),
                  systemHeaders=sysHash,systemCount=sysCount,reference=proof['reference'])
        # Use the same producer flags and exact exercise headers to measure data layout.
        spec['layout']=abi_layout(flags(spec,s,prefix))
        metadata['targets'][app]=spec
        print(app,'inputs',len(objects)-1,'shared',len(so),'modelHeaders',len(selected),'system',sysCount,flush=True)
    total=sum(x[0].stat().st_size for x in collected.values())+sum(x['size'] for x in libs.values())
    check(total<320*1024**2,'kit too large')
    check(not any(b'/home/' in canonical(v) for v in metadata.values()),'host path in recipe')
    kit=ensure_new(a.output)
    remnants=Counter()
    for rel,(src,pin) in sorted(collected.items()):
        f=copyfrom(src,kit/rel,pin)
        if rel.startswith('Objects/'):
            content=f.read_bytes()
            for field,path in [('source',s),('build',c)]:
                if bytes(path) in content:remnants[field]+=1
    with zipfile.ZipFile(a.runtime_zip) as payload:
        for lib,desc in sorted(libs.items()):
            check('/' not in safe(lib) and desc['part']=='developer','invalid library name')
            name=libprefix+lib
            check(payload.namelist().count(name)==1,'ambiguous library')
            image=payload.read(name)
            check(len(image)==desc['size'] and digest(image)==desc['sha256'],'library integrity')
            f=kit/'lib'/lib
            f.parent.mkdir(exist_ok=True)
            with f.open('xb') as stream:stream.write(image)
    metadata['files']=files(kit)
    put(kit/'manifest.json',metadata)
    pin=sha(kit/'manifest.json')
    check(pin == '78909082304c40e4de6a9cd6bf616bf2989954881aedc3fa7f6c62c131dd33be',
          'Objects, headers or system tools differ from the approved local experiment')
    check(kit_index(kit,pin)==metadata,'kit changed')
    def part(prefix,suffix=''):
        items=[v[0] for k,v in metadata['files'].items() if k.startswith(prefix) and k.endswith(suffix)]
        return dict(count=len(items),bytes=sum(items))
    brief={a:{k:spec[k] for k in ('reference','layout','systemCount','systemHeaders','libraries')} for a,spec in metadata['targets'].items()}
    report=dict(schema=1,manifest=pin,approval=sha(a.approval),version=pins['version'],target=pins['target'],
        sourceChecks=len(rules['code']),profile=pins['profile'],layout=pins['releaseLayout'],tools=metadata['toolchain'],
        inputs=part(''),rdk=part('Include/Rdk/'),objects=part('Objects/','.o'),archives=part('Objects/','.a'),
        dependencyVersion=pins['runtimeVersion'],runtimeSha256=pins['developer'],shared=part('lib/'),sameSharedFiles=True,
        embeddedObjectPaths=dict(remnants),recipeContainsHostPath=False,targets=brief,publicRedistributionApproved=False)
    put(a.report,report)
    print('kit',pin,'bytes',total,'object paths',dict(remnants),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--local-test', action='store_true', required=True)
    for key in ('source','build','approval','layout','runtime-layout','runtime-zip','output','report'):
        p.add_argument('--'+key,type=Path,required=True)
    synthesize(p.parse_args())
