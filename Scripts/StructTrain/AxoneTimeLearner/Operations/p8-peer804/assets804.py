"""Qualify loader assets and the execution SDK for 24 engineering checks.
No test executable is copied or started. Build 801 remains isolated.
"""
import json, os, shutil, sys, traceback
from pathlib import Path
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer804-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_recovery_assets804' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=1800) and
     not P['Native_allowed'] and not P['compiler_allowed'],'assets_only')
ctx=support.PeerControl(804,Path(__file__),P,source_files=4)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p8-assets804-01'
SDK=support.C.parent/'nmsdk-axone-sdks/686dbaf1'
INI=D/'Runtime/p8-local801-01/NeuroModelerConsole.ini'


def receipt(own,stage,folder):
    origin=support.C/f'p8-peer{stage}-aqua3060-01'
    prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/'+folder+'/'
    for name in ('verification.json','owner.json'):
        need((origin/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],prefix+name),'receipt_'+folder)
    proof=support.read(origin/'verification.json')
    need(support.natural(support.read(origin/'owner.json')) and proof['complete'],'closed_'+folder)
    return proof


def worker():
    v=dict(complete=False,Native_executed=False,compiler_executed=False,scientific_admission=False)
    try:
        own,_=ctx.declaration()
        profile=receipt(own,803,'p8-profile803-closed')
        roster=receipt(own,802,'p8-fixture802-closed')['test_ids']
        ref=receipt(own,664,'p8-admission664')['runtime_manifest']
        need(support.ref(ref['path'])==ref and ref['sha256']==P['manifest_sha256'],'manifest')
        hist=support.read(ref['path'])
        need(Path(hist['windows_source_root'])==SDK and len(set(roster))==len(roster)==24 and
             all(x.startswith('AxoneLifecycle.') for x in roster),'sdk_roster')
        for path,h in P['runner_sha256'].items():
            need(support.record(SDK/'Scripts/StructTrain'/path)['sha256']==h,'runner_'+path)
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
        from Scripts.StructTrain.TimeLearner.native_gate import supported_specification,audit_junit
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.AxoneTimeLearner.main_execution_budget import OutputBudgetGuard
        need(source_closure(SDK)==hist['source_closure'],'unchanged_execution_sdk')
        verify_runtime(hist)
        need(shutil.disk_usage(D).free>265*support.GIB,'free_disk')
        folder=OUT/'assets'
        OUT.mkdir(exist_ok=False);folder.mkdir(exist_ok=False)
        dlls=profile['dll_sources']
        need(len(dlls)==len(hist['resolved_libraries'])==17,'assets')
        sources={}
        for old in hist['resolved_libraries']:
            name=Path(old['path']).name
            rec=dlls[name]
            need(support.ref(rec['path'])==rec and rec['sha256']==old['sha256'] and rec['bytes']==old['size'],'dll_'+name)
            sources[name]=Path(rec['path'])
        qt=hist['runtime_auxiliary_files']['qt.conf']
        need(file_record(Path(qt['path']))==qt,'qt_conf')
        need(INI.read_bytes()==Path(hist['app_ini']['path']).read_bytes().replace(b'686dbaf1',b'p8-local800-01'),
             'ini_relocation_only')
        sources.update({'qt.conf':Path(qt['path']),INI.name:INI})
        for name,path in sources.items():
            shutil.copyfile(path,folder/name)
            need(support.record(path)==support.record(folder/name),'copy_'+name)
        need(len(sources)==19 and set(sources)=={x.name for x in folder.iterdir()},'exact_assets')
        verify_runtime(hist)
        need(source_closure(SDK)==hist['source_closure'],'execution_sdk_after')
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
                 loader_only=True,staged_files={n:support.ref(folder/n) for n in sources},
                 execution_sdk=str(SDK),execution_head=hist['source_closure']['root']['head'],
                 compile_sdk='p8-local800-01',test_ids=roster,executable_staged=False)
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
