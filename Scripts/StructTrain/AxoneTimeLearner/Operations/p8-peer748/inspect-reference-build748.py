"""Read exact accepted compiler cache and resources before the new ABI build."""
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer748-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_reference748_build_inspection' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('compiler_allowed','Native_allowed','models_allowed','SDK_mutation_allowed')),'metadata_only748')
ctx=support.PeerControl(748,Path(__file__),P,source_files=5)
OUT=D/'Reviews/p8-reference748-build-inspection-01'
def worker():
    value=dict(complete=False,compiler_executed=False,Native_executed=False,SDK_modified=False,scientific_runtime_admitted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        index=D/'Reviews/p8-conduction735-runtime-admission-01/protected-inputs.json'
        support.need(support.record(index)==dict(bytes=659284,sha256='c8acde29829d4d883a921e1abf0f4bda03036a3699efc5ebc2e31ee121681418'),'accepted735_index')
        rows=support.read(index);paths=[Path(name) for name in rows if Path(name).name=='CMakeCache.txt']
        caches=[]
        keys=('CMAKE_COMMAND','CMAKE_MAKE_PROGRAM','CMAKE_CXX_COMPILER','CMAKE_C_COMPILER','CMAKE_TOOLCHAIN_FILE','CMAKE_BUILD_TYPE',
            'CMAKE_GENERATOR','CMAKE_HOME_DIRECTORY','Qt5_DIR','Qt5Core_DIR','VCPKG_TARGET_TRIPLET','VCPKG_INSTALLED_DIR','Z_VCPKG_ROOT_DIR','BUILD_TESTING')
        for path in paths:
            support.need(support.record(path)==rows[str(path)] and path.stat().st_size<=1024**2,'unchanged_bounded_actual_cache')
            selected={}
            for line in path.read_text(encoding='utf-8-sig').splitlines():
                if '=' not in line or line.startswith(('#','//')):continue
                lhs,rhs=line.split('=',1);name=lhs.split(':',1)[0]
                if name in keys:selected[name]=rhs
            caches.append(dict(cache=support.ref(path),selected=selected))
        resource=support.load('inspection748_resources',OWN/'p8_local_cohort_dispatch.py').resources()
        import shutil
        value.update(complete=True,producer_root=own['root_commit'],candidate_root=P['candidate_root'],candidate_pulse=P['candidate_pulse'],
            accepted_cache_count=len(caches),actual_caches=caches,resources=resource,free_C=shutil.disk_usage(C).free,free_E=shutil.disk_usage(D).free,
            cache_profile_available=bool(caches),new_build_started=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())