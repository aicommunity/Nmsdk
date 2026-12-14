"""Verify both consumer handoffs on genuine startup metadata without publishing."""
import copy
import json
from pathlib import Path
import sys
import traceback
from unittest.mock import patch
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer791-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_consumer_reconstruction791' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_tickets_allowed')) and
    P['limits']==dict(memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600),'finite_metadata_only')
ctx=support.PeerControl(791,Path(__file__),P,source_files=12)


def worker():
    result=dict(complete=False,models_executed=False,new_claims_created=False,new_reservations_created=False,
                actual200_admitted=False,archives_published=False,scientific_reading_performed=False)
    try:
        own,_=ctx.declaration()
        import p8_single_frozen_consumer as mod
        import p8_cohort_case_publication as pub
        import p8_frozen_evaluation_reading as reader
        cache={}
        def raw(name):
            if name not in cache:cache[name]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],name)
            return cache[name]
        old=raw(mod.WORKSPACE.replace('evaluation616-span200','evaluation616619-bindings'))
        support.need(mod.builder.record(old)==mod.archive.BINDING_RECORD,'exact620')
        selected=json.loads(old)
        attempt='p8-evaluation613-n15-span50-r01-seq-01'
        case=selected['cases'][attempt]
        selected.update(cases={attempt:case},nodes={'AQUA3060':selected['nodes']['AQUA3060']},
                        outstanding_unstarted_spans_ms=[100,200])
        published=mod.encoded(selected)
        auth=dict(kind='axone_P8_single_started_frozen_binding_authority',schema_version=1,span_ms=50,
                  binding_record=mod.builder.record(published),admission_record=case['admission_Git_record'])
        support.need(auth['binding_record']==P['fixture772'],'exact772')
        for role,engine,name in [('publish',pub,'watch_cases'),('read',reader,'read_published_cases')]:
            path=ctx.out/(role+'-50.json')
            view,binding=mod.verify(raw,published,auth,path,50)
            support.need(binding==selected,'actual_50_reconstruction')
            # Isolate side effects. Check call signatures and forwarding only.
            with patch.object(mod,'prepare',return_value=(view,binding,path)) as prepare, \
                 patch.object(engine,name,autospec=True) as boundary:
                if role=='publish':
                    mod.publish(ctx,support)
                    support.need(boundary.call_args.args[2]==selected and boundary.call_args.kwargs==
                        dict(contract=view,binding_filename=path.name),'publish_contract')
                else:
                    mod.read(ctx,data_root=None,output=None,sealer=None,pool=None,evaluation_reader=None,input_bytes=None)
                    args=boundary.call_args.kwargs
                    support.need(args['archive_contract'] is view and args['binding_path']==path and
                        args['maximum_wait_seconds']==P['maximum_wait_seconds'],'read_contract')
                prepare.assert_called_once_with(ctx,role)
                boundary.assert_called_once()
        faults=[]
        def reject(label,fn,reason):
            try:fn()
            except (ValueError,FileNotFoundError) as error:
                support.need(reason in str(error),'fault_boundary_'+label)
                faults.append(label)
            else:raise ValueError('accepted_'+label)
        def absent(name):
            raise FileNotFoundError(name)
        reject('unstarted200',lambda:mod.reconstruct(absent,200),'616-span200-startup-01/raw-inventory.json')
        reject('wrong_node100',lambda:mod.reconstruct(raw,100),'original616_only')
        dest=ctx.out/'must-not-exist.json'
        reject('50_as_200',lambda:mod.verify(raw,published,auth,dest,200),'consumer_duration')
        reject('changed_binding',lambda:mod.verify(raw,published+b' ',auth,dest,50),'consumer_published_bytes')
        stale=copy.deepcopy(selected)
        stale['cases'][attempt]['native_identity']['creation_filetime']='1'
        other=mod.encoded(stale)
        wrong=dict(auth,binding_record=mod.builder.record(other))
        reject('internally_consistent_stale_pin',lambda:mod.verify(raw,other,wrong,dest,50),'consumer_startup_reconstruction')
        def corrupt(name):
            return raw(name)+(b' ' if name.endswith('native-gate/process/owned-process.json') else b'')
        reject('changed_startup',lambda:mod.verify(corrupt,published,auth,dest,50),'exact_original_startup_member')
        support.need(not dest.exists() and len(faults)==6,'no_rejected_binding_emitted')
        ctx.declaration()
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            fixture_record=auth['binding_record'],metadata_files=len(cache),faults_rejected=faults,
            qualified_mocked_dispatch_only=['publish','read'],reconstructed_original50_twice=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
