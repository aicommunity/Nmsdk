"""One real queue616 Test200 publish service, started after independently observed execution."""
from pathlib import Path
import sys,traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer846-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
ctx=support.PeerControl(846,Path(__file__),P,source_files=12)


def worker():
    v=dict(complete=False,models_executed=False,Native_executed=False,full_P8_accepted=False,
           new_claims_created=False,new_reservations_created=False)
    try:
        own,_=ctx.declaration()
        sys.path.insert(0,str(OWN))
        import p8_frozen200_service as service
        support.need(service.single.ATTEMPT=='p8-evaluation613-n15-span200-r01-seq-01' and
            service.single.WORKSPACE==P['binding_workspace'],'only_original_200')
        support.save(ctx.out/'before-service.json',dict(producer_root=own['root_commit'],
            producer_bin=own['bin_commit'],role='publish',binding=P['selected_frozen_binding']))
        result=service.execute(ctx,support,'publish')
        v['result']=result
        ctx.declaration()
        v['complete']=result['complete']
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
