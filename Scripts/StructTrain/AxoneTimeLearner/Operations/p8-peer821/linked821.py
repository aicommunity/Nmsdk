"""Attest already-linked bytes after the negative helper cleanup. No execution."""
import ctypes, hashlib, os, shutil, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer821-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
GIB,MIB=support.GIB,support.MIB
need(P['kind']=='axone_P8_linked821' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800) and
     not any(P[k] for k in ('Native_allowed','compiler_allowed','scientific_TrainCal_allowed')),'metadata_only')
ctx=support.PeerControl(821,Path(__file__),P,source_files=5)
C=support.C.parent
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SRC=C/'nmsdk-axone-sdks/p8-local810-01'
SDK=C/'nmsdk-axone-sdks/686dbaf1'
BUILD=C/'nmsdk-axone-builds/p8-local811-01'
BIN=D/'Runtime/p8-local811-01'
EXE=BIN/'Test_PulseLib_StorageComponents.exe'
OUT=D/'Reviews/p8-recovery821-01'
RUN=OUT/'runtime'
CASE=OUT/'checks'
def receipt(own,stage,folder):
    origin=support.C/f'p8-peer{stage}-aqua3060-01'
    prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/'+folder+'/'
    for name in ('verification.json','owner.json'):
        need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt_'+folder)
    proof=support.read(origin/'verification.json')
    need(support.natural(support.read(origin/'owner.json')) and proof['complete'],'closed_'+folder)
    return proof


def snapshot():
    rows=[]
    for p in SRC.rglob('*'):
        need(not p.is_symlink() and not p.is_junction(),'no_link')
        if p.is_file():
            b=p.read_bytes()
            h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            rows.append((p.relative_to(SRC).as_posix(),h))
    digest=hashlib.sha256(''.join(h+' '+p+'\n' for p,h in sorted(rows)).encode()).hexdigest()
    need(len(rows)==3912 and digest==P['namespace'],'pinned_sources')
    return digest



def qualify(build,source):
    need(build['before']==build['after']==source['namespace']==snapshot() and
         build['cache']==support.ref(BUILD/'CMakeCache.txt') and build['executable']==support.ref(EXE),
         'closed_build_inputs')
    need([support.record(BUILD/n)['sha256'] for n in ('CMakeCache.txt','build.ninja','CMakeFiles/rules.ninja')]==
         P['build_files'],'profile812')
    need([(q['label'],q['returncode']) for q in build['commands']]==[('configure',0),('compile',0)]
         and all(support.ref(q['log']['path'])==q['log'] for q in build['commands']),'compile_commands')
    logged=[l.split('\t')[3].replace('\\','/') for l in (BUILD/'.ninja_log').read_text().splitlines() if not l.startswith('#')]
    graph=(BUILD/'build.ninja').read_text().replace('\\','/').replace('$:',':')
    lib=BIN/'Lib.CMake/Nmsdk-PulseLib.core.lib'
    link,=[x for x in graph.split('\nbuild ') if x.startswith(EXE.as_posix()+': CXX_EXECUTABLE')]
    archive,=[x for x in graph.split('\nbuild ') if x.startswith(lib.as_posix()+': CXX_STATIC_LIBRARY')]
    need(lib.as_posix() in link.split('\n\n')[0] and lib.as_posix() in logged and EXE.as_posix() in logged,'link_chain')
    records=[]
    for name in ('NAxoneSegment','NPulseLibrary','AxoneLocalTraining','AxoneArborLocalSequence','Test_PulseLib_AxoneLocalTraining','Test_PulseLib_AxoneLifecycle'):
        obj,=[x for x in logged if x.endswith('/'+name+'.cpp.obj')]
        path=SRC/('Tests/Integration/Libraries' if name.startswith('Test_') else ('Libraries/Nmsdk-PulseLib/Core/TimeLearner' if name.startswith('Axone') else 'Libraries/Nmsdk-PulseLib/Core'))/(name+'.cpp')
        rule,=[x for x in graph.splitlines() if x.startswith('build '+obj+': CXX_COMPILER')]
        need(path.as_posix() in rule and obj in (link if name.startswith('Test_') else archive).splitlines()[0],
             'consumed_object_'+name)
        records.append(dict(source=support.ref(path),object=support.ref(BUILD/obj)))
    need(len(logged)==len(set(logged))==579 and logged[-1]==EXE.as_posix() and
         support.record(BUILD/'.ninja_log')['sha256']==P['ninja'],'final_link_logged')
    need(all(support.ref(t['path'])==t for t in build['tools']),'compiler_inputs')
    with EXE.open('rb') as f:
        need(f.read(2)==b'MZ','image')
        f.seek(60);offset=int.from_bytes(f.read(4),'little')
        f.seek(offset)
        need(f.read(6)==b'PE\x00\x00\x64\x86','PE_AMD64')
    return dict(records=records,archive=support.ref(lib),ninja_log=support.ref(BUILD/'.ninja_log'),
                executable=support.ref(EXE))


def worker():
    from p8_peer_closed_transport import closed_actor
    v=dict(complete=False,compiler_executed=False,Native_executed=False,scientific_admission=False,
           original_owner_natural=False,original_attempt_accepted=False)
    try:
        own,_=ctx.declaration()
        origin=support.C/'p8-peer811-aqua3060-01'
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-build811-failed/'
        files={}
        for name in P['evidence']:
            path=origin/name
            need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt_'+name)
            files[name]=support.record(path)
        need(all(files[k+'.json']['sha256']==P[k] for k in ('verification','owner')),'same_failed_attempt')
        build=support.read(origin/'verification.json')
        owner=support.read(origin/'owner.json')
        identity=dict(pid=15572,creation_filetime='134415679865516100',job='Local\\AxoneWorker-82c8b12b-ea81-4dab-bf76-ec61d9d5cbfb')
        actual=closed_actor(origin/'owned-job',identity,dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=14400))
        need(actual['result']==owner and actual['reported_peak_within_budget'] and not actual['natural_success'] and
             owner['validity']=='valid' and owner['execution']=='descendants_remaining' and owner['returncode']==1 and
             owner['descendants_terminated'] and owner['descendants_at_main_exit']==owner['job_pids_after_main_signal']==[11920],
             'closed_negative_owner')
        obs=support.read(origin/'outer-membership-query.json')['observations']
        need(all(x['success'] and x['assigned']==x['present']==0 for x in obs[-2:]) and len(obs)>=2,'empty_job')
        actors={r['pid']:r for r in build['remaining']}
        need(len(build['remaining'])==3 and set(actors)=={5752,11920,15572} and
             actors[15572]['creation_filetime']==identity['creation_filetime'] and
             Path(actors[5752]['executable'])==Path(os.environ['SystemRoot'])/'System32/conhost.exe' and
             Path(actors[11920]['executable'])==Path(build['tools'][2]['path']).parent/'vctip.exe' and
             actors[11920]['creation_filetime']=='134415680279089386','observed_helper')
        need(build['finished'] and not build['complete'] and not build['Native_executed'] and 'error' not in build and
             build['helper_error'].strip().endswith('ValueError: P8_peer_control_stable_build') and
             build['controlled_retirement'] is None and build['executable']['sha256']==P['exe'],'only_postlink_error')
        source=receipt(own,810,'p8-source810-closed')
        link=qualify(build,source)
        need(all(support.record(origin/n)==r for n,r in files.items()) and
             link['executable']==build['executable']==support.ref(EXE),'unchanged_artifacts')
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                 original_proof=files['verification.json'],original_owner=files['owner.json'],
                 helper_pid_observed=11920,link=link,scope='AxoneLifecycle_only')
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
