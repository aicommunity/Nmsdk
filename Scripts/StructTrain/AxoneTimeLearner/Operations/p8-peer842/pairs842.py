"""Audit all retained activity Train and Joint streams after partial closure."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer842-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs842' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=3600) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(842,Path(__file__),P,source_files=14)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    v=dict(complete=False,models_executed=False,classification_evaluated=False,
           partial_run_accepted=False,negative_controls=[],observations=[])
    try:
        own,_=ctx.declaration()
        import p8_cohort_independent_reading as context_reader
        import p8_sealed_window_diagnostic as diagnostic
        folder=support.C/'p8-reader607-context-frozen-01'
        need(support.record(folder/'verification.json')['sha256']==P['context_proof'] and
             support.record(folder/'owner.json')['sha256']==P['context_owner'] and
             support.natural(support.read(folder/'owner.json')),'context')
        context_reader.load_reader_context(folder/'modules',support.read(folder/'verification.json')['records'])
        import p8_paired_train as pairs
        import copy
        blob=lambda path:ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        base='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-fixture802-closed/'
        proof=diagnostic.read_json(blob(base+'verification.json'))
        need(proof['complete'] and support.natural(diagnostic.read_json(blob(base+'owner.json'))),'known_reference')
        refs={r['span_ms']:r for r in proof['cases']}
        import p8_train_closure as closure
        policy=diagnostic.read_json(blob('Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/operations-v1/read-full-activity702.json'))
        pin=policy['activity_binding_record']
        import p8_bounded_pair as paired
        archives=[diagnostic.SealedWindows(D,*q,support) for q in P['archives']]
        import p8_scientific_parent_reading as parent
        from p8_scientific_artifact_reading import json_record
        from p8_local_train_reading import LocalTrainStream
        from p8_train_points import FOLDER
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pairs841-closed/'
        previous=diagnostic.read_json(blob(prefix+'verification.json'))
        need(previous['complete'] and previous['contrast_status']=='diagnostic_only' and
             support.natural(diagnostic.read_json(blob(prefix+'owner.json'))),'known_reading')
        out=D/'Reviews/p8-all842-01'
        out.mkdir(exist_ok=False)
        v.update(cases=[],full_TrainCal_accepted=False,calibration_read=False,post_hoc=True)
        for a,path,old in zip(archives,P['actual'],previous['runs'],strict=True):
            checked=closure.closed_run(a,'activity','AQUA3060',pin)
            need(all(old[k]==q for k,q in checked.items()) and not checked['producer_complete'],'same_closed')
            raw=blob(path)
            need(raw==a.raw('inputs/runtime-case.json'),'declared')
            case=diagnostic.read_json(raw)
            need(case==diagnostic.read_json(a.raw(FOLDER+'case.json')),'configuration')
            class Joint:
                root=a.root/FOLDER
                def json(self,name):
                    need(name=='joint0.json','one_joint')
                    return diagnostic.expand(a.raw(FOLDER+name+'.zlib'))
                def accept_frame(self,record):
                    a.frame(FOLDER,record,'joint0.csv.qcf')
            study=Joint()
            def header(name):return diagnostic.expand(a.raw(FOLDER+name+'.json.zlib'))
            initial=header('initial-fingerprints')
            report=header('training-report')
            receiver,=report['receivers']
            train=LocalTrainStream(case,initial,out,{'R01':receiver['training_at_closed_session']})
            windows=header('training-windows')['windows']
            need(len(windows)==128,'all_train')
            details=[]
            for i,rec in enumerate(windows):
                base='train'+str(i)
                need(rec['path']==base+'.json.zlib','ordered')
                a.member(FOLDER+rec['path'])
                value=json_record(study.root,rec)
                for k,suffix in [('dense','.csv.qcf'),('feedback','-feedback.csv.qcf')]:
                    a.frame(FOLDER,value['traces'][k],base+suffix)
                read=train.consume(study.root,value)
                fb=train.feedback['R01'][-1]
                events=read['receivers'][0]['neuron_events']
                need(fb['every_feedback_sample_checked'] and fb['every_actual_local_edge_and_trace_state_checked'] and
                     len(events)==len(fb['actual_origin_events']),'actual_feedback')
                details.append(dict(i=i,purpose=value['purpose'],origin=len(fb['actual_origin_events']),
                    outputs=len(events),increments=fb['increments_s'],ticks=train.local_captures['R01'][-1]['before_ticks']))
                if i%16==0:support.save(out/(a.root.name+'-progress'+str(i)+'.json'),dict(last_read=i))
            full=train.finish(report)
            joint,_=parent.fresh_joint(study,train)
            row,=full['receiver_outcomes']
            need(full['complete'] and joint['complete'] and len(details)==128 and row['batch_readings']==120,'train_joint')
            detail=support.save(out/(a.root.name+'.json'),dict(training=full,joint=joint,windows=details))
            v['cases'].append(dict(attempt=a.root.name,train=row,selected_files=len(a.verify_after()),joint=joint,
                detail=detail,output_spikes=sum(x['outputs'] for x in details),
                origin_events=sum(x['origin'] for x in details),joint_output_spikes=len(study.json('joint0.json')['receivers'][0]['neuron_events']),
                nonzero_windows=sum(any(x['increments']) for x in details),delay_grids=sorted(set(tuple(x['ticks']) for x in details)),
                terminal_counts=sorted(set(tuple(x) for x in full['terminal_packet_counts']))))
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
