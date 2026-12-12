"""Read the actual frozen parent inputs. No startup or consumer admission."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer806-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_reader200_inputs806' and P['node']=='AQUA3060' and
    P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=900) and
    'selected_frozen_binding' not in P and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','publication_allowed','binding_creation_allowed')),'read_only')
ctx=support.PeerControl(806,Path(__file__),P,source_files=17)


def worker():
    v=dict(complete=False,Native_executed=False,Test200_execution_attested=False,binding_created=False,
           archive_published=False,scientific_reading_performed=False,threshold_selected=False)
    try:
        own,_=ctx.declaration()
        import p8_frozen200_service as service
        support.need(P['files']==[service.ADMISSION,*service.INPUTS],'exact_input_paths')
        evidence,_,_,_=service.prepare_reader(ctx,support)
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],input_proof=evidence)
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
