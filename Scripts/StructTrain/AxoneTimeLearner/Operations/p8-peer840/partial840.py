"""Preserve both timed-out activity cases without admitting or repeating either."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer840-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_partial840' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'archives_only')
ctx=support.PeerControl(840,Path(__file__),P,source_files=8)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
BIND='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/activity-execution-bindings-v1/actual698699.json'


def worker():
    v=dict(complete=False,models_executed=False,scientific_reading_complete=False,
           full_P8_accepted=False,new_claims_created=False,new_reservations_created=False,
           prior_failures={},cases={},published={})
    try:
        own,_=ctx.declaration()
        import p8_activity_case_archive as contract
        import p8_activity_publication as pub
        from p8_peer_closed_transport import inventory
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        for n,pins in P['failed_services'].items():
            f=support.C/f'p8-peer{n}-aqua3060-01'
            need([support.record(f/k)['sha256'] for k in ('owner.json','verification.json')]==pins,'failed_receipt_pin')
            o=support.read(f/'owner.json');q=support.read(f/'verification.json')
            need(o['all_processes_closed'] and o['returncode']==1 and q['finished'] and not q['complete'],'prior_closed')
            v['prior_failures'][n]=dict(owner=o,verification=q)
        path=support.C/'p8-peer700-aqua3060-01/bindings.json'
        need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BIND),'pinned_actual')
        binding=contract.bindings(path)
        need(sorted(r['attempt_id'] for r in binding['cases'])==sorted(P['attempts']),'specific_pair')
        sealer=support.load('activity840_sealer',OWN/'Seal-Server15Attempt.py')
        pool=DiskCapacity(support.C/'p8-activity691-capacity-v1')
        for row in binding['cases']:
            key=row['attempt_id'];src=Path(row['origin_primary']);dst=D/'NativeChecks'/key
            need(src==D/'Cohorts/p8-activity691-aqua3060-01'/key,'original')
            contract.immutable_scope(src,row)
            for folder,role,limits in [('owned-job','owner',contract.OWNER),('native-gate/process','native',contract.NATIVE)]:
                closed=contract.closed_actor(src/folder,contract.actor(row[role+'_identity']),limits)
                need(not closed['natural_success'] and closed['reported_peak_within_budget'] and
                     not closed['result']['descendants_terminated'],'closed_unsuccessful')
            before,total=inventory(src,8*1024**3,50000)
            existing=dst.exists()
            if not existing:
                pub.prepare_archive(src,data_root=D,binding_path=path,contract=contract)
            status=contract.terminal(dst)
            need(status['complete'] is status['full_numeric_TrainCal_reading_eligible'] is
                 status['actual_runtime_capture_complete'] is False and status['assertion_status']=='not_assessed' and
                 status['validity']=='incomplete_test_observation','no_scientific_success')
            copied,_=inventory(dst,8*1024**3,50000)
            need(all(copied.get(k)==h for k,h in before.items()) and inventory(src,8*1024**3,50000)==(before,total),
                 'unchanged_original_and_archive')
            extra=set(copied)-set(before)
            need('activity-binding.json' in extra and len(extra)==21 and
                 all(x.startswith('retained-runtime/') for x in extra-{'activity-binding.json'}),'only_expected_extras')
            v['cases'][key]=dict(source_files=len(before),source_bytes=total,existing_copy=existing,status=status)
        for key in P['attempts']:
            result=pub.seal_and_settle(D/'NativeChecks'/key,data_root=D,sealer=sealer,contract=contract,pool=pool)
            v['published'][key]=result
            need(result['quantity_settled'] and result['status']==v['cases'][key]['status'],'settled_negative')
        ctx.declaration()
        v['complete']=True
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
