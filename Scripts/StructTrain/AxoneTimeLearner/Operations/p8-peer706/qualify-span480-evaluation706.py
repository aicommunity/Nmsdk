import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer706-source-01')
sys.path.insert(0,str(own))
import p8_peer_control_support as support
import p8_span480_evaluation as execution
p=support.read(own/'protocol.json')
support.need(p['kind']=='axone_P8_frozen480_runtime_qualification' and p['node']=='AQUA3060' and
    p['Native_allowed'] is p['models_allowed'] is p['new_reservations_allowed'] is
    p['first_claim_consumption_allowed'] is False,'explicit_qualification_only')
ctx=support.PeerControl(706,Path(__file__),p,source_files=11)
if __name__=='__main__':raise SystemExit(execution.qualification(ctx,support,p) if sys.argv[1:]==['--worker'] else ctx.run())
