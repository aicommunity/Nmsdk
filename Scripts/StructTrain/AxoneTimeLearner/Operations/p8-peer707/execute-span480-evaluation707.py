"""One original frozen480 Evaluation; the actual case Job is stored on E:."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer707-source-01')
sys.path.insert(0,str(own))
import p8_peer_control_support as support
import p8_span480_evaluation as execution
p=support.read(own/'protocol.json')
support.need(p['kind']=='axone_P8_frozen480_scientific_execution' and p['node']=='AQUA3060' and
    p['Native_allowed'] is p['models_allowed'] is p['first_claim_consumption_allowed'] is True and
    p['Train_allowed'] is p['Cal_allowed'] is p['new_reservations_allowed'] is p['automatic_retry_allowed'] is False and
    p['limits']==execution.OWNER,'one_exact_frozen_case_no_retraining_or_retry')
ctx=support.PeerControl(707,Path(__file__),p,source_files=11)
ctx.job=execution.PRIMARY/'owned-job'
if __name__=='__main__':
    if sys.argv[1:]==['--worker']:raise SystemExit(execution.execute(ctx,support,p))
    support.need(not execution.PRIMARY.exists(),'fresh_owned_primary_required_no_automatic_replay')
    raise SystemExit(ctx.run())
