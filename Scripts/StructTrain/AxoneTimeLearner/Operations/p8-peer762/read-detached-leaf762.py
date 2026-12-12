"""Correct only761's incomplete Git scope; reuse its exact scientific reader."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
OWN=C/'p8-peer762-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_D4_full_reading762_scope_correction' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed')),
    'same_read_only_science_scope762')
prior=C/'p8-peer761-aqua3060-01';closed=support.read(prior/'owner.json');failed=support.read(prior/'verification.json')
support.need(closed['returncode']==1 and closed['validity']=='valid' and closed['all_processes_closed'] is True and
    closed['descendants_terminated'] is False and closed['process_times']['creation_filetime']=='134415440300854840' and
    failed['complete'] is failed['models_executed'] is failed['Native_executed'] is False and
    'P8_peer_control_actual_git_read_or_private_import' in failed['error'],'closed761_only_Git_scope_failure')
support.need((OWN/'read-detached-leaf761.py').read_bytes()==(C/'p8-peer761-source-01/read-detached-leaf761.py').read_bytes(),
    'unchanged761_full_stream_scientific_reader')
reader=support.load('full_D4_reader762',OWN/'read-detached-leaf761.py')
reader.ctx=support.PeerControl(762,Path(__file__),P,source_files=10)
reader.P=P;reader.OWN=OWN;reader.OUT=reader.D/'Reviews/p8-leaf762-independent-reading-01'
if __name__=='__main__':raise SystemExit(reader.worker() if sys.argv[1:]==['--worker'] else reader.ctx.run())
