"""One new D4 TU, immutable96-object/DLL basis; no scientific body execution."""
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer755-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_detached_leaf755_single_TU' and P['node']=='AQUA3060' and
    P['new_codegen_units']==1 and P['retained_objects']==96 and P['compiler_allowed'] is P['link_allowed'] is True and
    P['test_bodies_allowed'] is P['scientific_retry_allowed'] is False and P['maximum_output_bytes']==4*GIB and
    P['limits']==dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=7200),'finite755_codegen_only')
ctx=support.PeerControl(755,Path(__file__),P,source_files=11)
OUT=D/'Reviews/p8-detached-leaf755-build-01'
TEST='Tests/Integration/Libraries/Test_PulseLib_AxoneP8LeafReplay.cpp'
ID='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf'

def worker():
    value=dict(complete=False,compiler_executed=False,successful_new_OBJ_saved=False,
        new_executable_linked=False,Native_bodies_executed=False,scientific_runtime_admitted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        original=OWN/'compile-conduction-passive734.py'
        support.need(original.read_bytes()==(C/'p8-peer734-source-01'/original.name).read_bytes(),'unchanged_original734_build_procedure')
        builder=support.load('D4_755_qualified_single_TU_builder',original)
        # Only this newly loaded Python module's bindings change. The closed734
        # source, SDK, old objects/DLLs, live jobs and compiler flags stay intact.
        builder.ctx=ctx;builder.OWN=OWN;builder.OUT=OUT;builder.TEST=TEST;builder.ID=ID;builder.P=P
        builder.support=support;builder.need=support.need;builder.read=support.read
        builder.record=support.record;builder.load=support.load
        result=builder.build(own,value)
        support.need(result['complete'] is True and result['compiled_units']==1 and result['retained_objects']==96 and
            result['old_objects_recompiled'] is False and result['scientific_runtime_admitted'] is False,'exact_finite_build_result')
        value.update(result);value['test_id']=ID;value['new_TU']=TEST
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
