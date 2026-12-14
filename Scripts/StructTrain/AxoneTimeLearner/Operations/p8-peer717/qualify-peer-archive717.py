"""Peer archive metadata/RPC controls plus actual unchanged AQUA regression."""
import copy
import json
from pathlib import Path
import sys
import traceback
import unittest
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer717-source-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_activity_peer_archive as peer
P=support.read(OWN/'protocol.json');peer.validate_profile(P)
support.need(P['kind']=='axone_P8_MINIPC_activity_archive_metadata_qualification' and P['node']=='AQUA3060',
    'explicit_central_read_only_archive_qualification')
ctx=support.PeerControl(717,Path(__file__),P,source_files=9)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_reservations_created=False,
        claims_changed=False,activity_peer_archive_metadata_qualified=False,whole_closed_peer_archive_qualified=False,
        scientific_reading_attested=False)
    try:
        own,_=ctx.declaration();base=D/'Reviews/p8-peer716-qualified-metadata-01'
        for name in ('verification.json','owner.json'):
            support.need((base/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-peer716-qualified/'+name),
                'exact_closed716')
        proof=support.read(base/'verification.json')
        support.need(proof['complete'] is proof['actual_peer_preclaim_controlplane_qualified'] is True and
            proof['Native_executed'] is proof['first_claim_consumed'] is False and len(proof['cases'])==2 and
            support.natural(support.read(base/'owner.json')),'actual_two_case_peer_preclaim')
        central=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-activity50-central712/verification.json'))
        admissions={r['admission']['case_id']:r['admission'] for r in central['cases']}
        ready_path=D/'Reviews/p8-capacity714-startup-01/service-ready.json'
        support.need(ready_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            RAW+'p8-capacity714-startup/service-ready.json'),'independently_pinned_service_ready')
        ready=support.read(ready_path);wire=D/'Reviews/p8-capacity714-q716-transcripts-01';faults=[]
        for case in proof['cases']:
            case_root=base/'cases'/case['case_id'];result=support.read(case_root/'result.json')
            support.need((case_root/'result.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+'p8-peer716-qualified/cases/'+case['case_id']+'/result.json'),'exact_original716_case_result')
            a=admissions[case['case_id']];rb=case['fresh_capacity_readback']
            req=wire/'requests'/Path(rb['request']['path']).name;resp=wire/'responses'/Path(rb['response']['path']).name
            for path,scope in [(req,'requests'),(resp,'responses')]:
                support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                    RAW+'p8-capacity714-q716-transcripts/'+scope+'/'+path.name),'exact_actual_wire_bytes')
            request=support.read(req);response=support.read(resp);owner=result['original_coordinator']
            def validate(q=request,r=response,rd=ready,readback=rb):
                return peer.validate_capacity_exchange(a,owner,readback,q,r,rd,support.record(req),support.record(resp),support.record(ready_path),
                    service_root=P['activity_peer_capacity_service_root'],expected_ready_record=P['activity_peer_capacity_ready_record'],role='qualification')
            validate()
            for key,bad in [('producer_root','0'*40),('active',False),('allocation_state','committed'),('request_record',{})]:
                changed=copy.deepcopy(response);changed[key]=bad
                try:validate(r=changed)
                except ValueError:faults.append(case['case_id']+':'+key)
                else:raise ValueError('bad_peer_capacity_reply_accepted_'+key)
            changed=copy.deepcopy(request);changed['role']='dispatch'
            try:validate(q=changed)
            except ValueError:faults.append(case['case_id']+':qualification_as_dispatch')
            else:raise ValueError('qualification_RPC_promoted_to_dispatch')
        profile_faults=[]
        for key,bad in [('activity_peer_profile','unknown'),('Native_allowed',True),('models_allowed',True),
            ('new_claims_allowed',True),('new_tickets_allowed',True),('new_reservations_allowed',True)]:
            changed=copy.deepcopy(P);changed[key]=bad
            try:peer.validate_profile(changed)
            except ValueError:profile_faults.append(key)
            else:raise ValueError('bad_peer_consumer_profile_accepted_'+key)
        # A separate fixture context holds the ORIGINAL published probe policy
        # and the NEW base code. It reads a real closed archive; no data or
        # owner/Native receipts are invented, and numeric eligibility stays false.
        aqua=ctx.out/'aqua-regression-context';aqua.mkdir(exist_ok=False)
        (aqua/'p8_activity_case_archive.py').write_bytes((OWN/'p8_activity_case_archive.py').read_bytes())
        (aqua/'protocol.json').write_bytes(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-activity696/protocol.json'))
        original=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-activity696/verification.json'))
        current=support.load('peer717_actual_AQUA_regression',aqua/'p8_activity_case_archive.py')
        status=current.terminal(D/'NativeChecks/p8-activity-archive-probe695-01')
        support.need(status==original['status'] and status['diagnostic_probe_capture_verified'] is True and
            status['full_numeric_TrainCal_reading_eligible'] is status['models_executed'] is False,'actual_AQUA_probe_status_unchanged')
        suite=unittest.defaultTestLoader.loadTestsFromName('test_archive_sealer_dispatch')
        tests=unittest.TextTestRunner(verbosity=2).run(suite)
        support.need(tests.wasSuccessful() and tests.testsRun==8,'all_new_and_legacy_sealer_routes')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            activity_peer_archive_metadata_qualified=True,actual_capacity_exchanges_checked=2,
            actual_wire_faults_rejected=faults,profile_faults_rejected=profile_faults,dispatch_tests_run=tests.testsRun,
            actual_AQUA_closed_archive_regression_unchanged=True,original_AQUA_status=status,
            peer_archive_source_record=support.record(OWN/'p8_activity_peer_archive.py'),
            base_archive_source_record=support.record(OWN/'p8_activity_case_archive.py'),
            full_peer_terminal_capture_publication_and_quantity_still_required=True,full_P8_accepted=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
