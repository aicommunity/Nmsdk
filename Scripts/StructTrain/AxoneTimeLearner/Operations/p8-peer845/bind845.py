"""Bind only the actual span200 child of queue616. No model invocation."""
from pathlib import Path
import sys,traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer845-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_actual_binding845' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'binding_only')
ctx=support.PeerControl(845,Path(__file__),P,source_files=9)


def worker():
    v=dict(complete=False,models_executed=False,scientific_reading_complete=False)
    try:
        own,_=ctx.declaration()
        import p8_single_frozen_consumer as single
        import p8_actual_frozen_binding as builder
        raw=lambda name:ctx.blob(ctx.receiver/'Bin',own['bin_commit'],name)
        source=support.C/'p8-peer634-aqua3060-01'
        prefix=builder.DOC+'p8-frozen-evaluation616-span200-startup-01/'
        proof=support.read(source/'verification.json')
        inv=proof['startup_inventory']
        need(support.natural(support.read(source/'owner.json')) and proof['complete'] and
             support.ref(inv['path'])==inv and inv['sha256']==P['startup_inventory_sha256'] and
             Path(inv['path']).read_bytes()==raw(prefix+'raw-inventory.json'),'original_observation')
        actual=single.reconstruct(raw,200)
        case=actual['cases'][single.ATTEMPT]
        need(case['native_identity']==proof['actual_Native'],'distinct_actual200')
        encoded=single.encoded(actual)
        authority=dict(kind='axone_P8_single_started_frozen_binding_authority',schema_version=1,
            span_ms=200,binding_record=builder.record(encoded),admission_record=case['admission_Git_record'])
        out=ctx.out/'evaluation616-span200.json'
        _,verified=single.verify(raw,encoded,authority,out,200)
        need(verified==actual and out.read_bytes()==encoded,'same_verified_binding')
        ctx.declaration()
        v.update(complete=True,selected_frozen_binding=authority,binding=support.ref(out),watcher634=proof)
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
