"""Compare generated Ninja settings and DLL sources in place. Never run Native."""
import json, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer803-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_profile803' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=1073741824,maximum_processes=16,maximum_wall_seconds=600) and
     not P['Native_allowed'] and not P['compiler_allowed'],'profile_only')
ctx=support.PeerControl(803,Path(__file__),P,source_files=4)

BASE='686dbaf1-axone-packet-ready-release-01'
CUR='p8-local801-01'
ROOT=support.C.parent/'nmsdk-axone-builds'


def read(tag,sdk):
 build=Path('C:/Projects/nmsdk-axone-builds')/tag
 text=(build/'build.ninja').read_text(encoding='utf-8').replace('\\','/').replace(tag,'BUILD').replace('/nmsdk-axone-sdks/'+sdk+'/', '/nmsdk-axone-sdks/SOURCE/')
 groups={}
 for block in text.split('\nbuild ')[1:]:
  header,*lines=block.split('\n')
  if ': CXX_COMPILER__' not in header and 'Test_PulseLib_StorageComponents.exe: CXX_EXECUTABLE' not in header: continue
  name=header.split(': CXX_')[0]
  if not (name.startswith(('Rdk/','Libraries/')) or 'Test_PulseLib_StorageComponents' in name):continue
  groups[name]={k:v for line in lines if line.startswith('  ') and ' = ' in line for k,v in [line.strip().split(' = ',1)] if k in ('FLAGS','LINK_FLAGS','LINK_LIBRARIES','DEFINES','INCLUDES')}
 return groups

def rules(tag,sdk):
 build=Path('C:/Projects/nmsdk-axone-builds')/tag
 text=(build/'CMakeFiles/rules.ninja').read_text(encoding='utf-8').replace('\\','/').replace(tag,'BUILD').replace('/nmsdk-axone-sdks/'+sdk+'/', '/nmsdk-axone-sdks/SOURCE/')
 return {r.splitlines()[0]:r.split('\n\n')[0] for r in text.split('\nrule ')[1:] if r.startswith(('CXX_COMPILER__','CXX_EXECUTABLE_LINKER__Test_PulseLib_StorageComponents_','CXX_STATIC_LIBRARY_LINKER__'))}


def profiles():
    rows=[]
    for tag,policy in [(BASE,'base'),(CUR,'current')]:
        build=ROOT/tag
        need([support.record(build/name)['sha256'] for name in P['files']]==P[policy],'files_'+tag)
        lines=(build/'CMakeCache.txt').read_text(encoding='utf-8').splitlines()
        flags={s.split(':')[0]:s.split('=',1)[1] for s in lines if ':BOOL=' in s}
        tools={s.split(':')[0]:s.split('=',1)[1].replace(chr(92),'/') for s in lines if s.split(':')[0] in
            ('CMAKE_AR','CMAKE_MT','CMAKE_RC_COMPILER','CMAKE_CXX_COMPILER','CMAKE_LINKER','CMAKE_MAKE_PROGRAM')}
        auto=support.read(build/'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents_autogen.dir/AutogenInfo.json',8*support.MIB)
        tools.update({k:v for k,v in auto.items() if k.endswith('_EXECUTABLE')})
        vcpkg,=[s.split('=',1)[1] for s in lines if s.startswith('Z_VCPKG_ROOT_DIR:')]
        rows.append((flags,tools,auto['PARALLEL'],vcpkg))
    (x,old,pa,va),(y,new,pb,vb)=rows
    changes={k:[x.get(k),y.get(k)] for k in set(x)|set(y) if x.get(k)!=y.get(k)}
    need(changes==P['bool_deltas'] and old==new and len(new)==9 and (pa,pb)==(6,2),'known_deltas')
    return dict(cache_bool_deltas=changes,vcpkg_roots=[va,vb],autogen_parallel=[pa,pb],
                tools={k:support.ref(v) for k,v in new.items()})


def compare(proof):
    a=read(BASE,'686dbaf1')
    b=read(CUR,'p8-local800-01')
    ra=rules(BASE,'686dbaf1')
    rb=rules(CUR,'p8-local800-01')
    need(len(ra)==373 and ra==rb,'normalized_rules')
    need(len(a)==1194 and len(b)==1201 and all(b.get(k)==v for k,v in a.items()),'common_flags')
    need(sum(k.endswith('.exe') and set(v)=={'FLAGS','LINK_FLAGS','LINK_LIBRARIES'} for k,v in a.items())==1
         and sum(set(v)=={'FLAGS','INCLUDES','DEFINES'} for v in a.values())==1193,'coverage')
    extra=sorted(set(b)-set(a))
    need(sorted(Path(n).name for n in extra)==sorted(k+'.cpp.obj' for k in P['added']),'added_units')
    for n in extra:
        need(any(Path(k).parent==Path(n).parent and v==b[n] for k,v in a.items()),'new_unit_profile_'+n)
    ref=proof['runtime_manifest']
    need(support.ref(ref['path'])==ref and ref['sha256']==P['manifest_sha256'],'664_manifest')
    manifest=support.read(ref['path'])
    dlls={}
    for item in manifest['resolved_libraries']:
        name=Path(item['path']).name
        parent=Path('C:/Qt/5.15.2/msvc2019_64/bin') if name.startswith('Qt') else support.C.parent/'nmsdk-axone-deps/v143-5cad-localqt-tests/x64-windows/bin'
        record=support.ref(parent/name)
        need(record['sha256']==item['sha256'] and record['bytes']==item['size'],'dll_'+name)
        dlls[name]=record
    need(len(dlls)==17,'dll_count')
    return dict(common_entries=len(a),rules=len(ra),new_units=extra,dll_sources=dlls,loaded_DLLs_verified=False,
                post_build_commands_identical=False,final_binary_verified=False)


def worker():
    v=dict(complete=False,Native_executed=False,compiler_executed=False,scientific_admission=False)
    try:
        own,_=ctx.declaration()
        origin=support.C/'p8-peer664-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-admission664/'
        for name in ('verification.json','owner.json'):
            need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt664')
        proof=support.read(origin/'verification.json')
        need(support.natural(support.read(origin/'owner.json')) and proof['complete'] and
             proof['backend_contract_checked'],'qualified664')
        v.update(profiles())
        v.update(compare(proof))
        need(profiles()['tools']==v['tools'],'stable_tools')
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
