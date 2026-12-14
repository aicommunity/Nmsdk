"""Read only the four sealed teacher pairs, preserving all timeouts."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer829-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_pairs829' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=5400) and
     P['indices']==[0,4,34,64,94,124] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(829,Path(__file__),P,source_files=14)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')


def worker():
    v=dict(complete=False,models_executed=False,classification_evaluated=False,
           partial_run_accepted=False,pairs=[],errors=[])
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
        blob=lambda path:ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
        base='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-fixture802-closed/'
        proof=diagnostic.read_json(blob(base+'verification.json'))
        need(proof['complete'] and support.natural(diagnostic.read_json(blob(base+'owner.json'))),'known_reference')
        refs={r['span_ms']:r for r in proof['cases']}
        import p8_bounded_pair as paired
        prefix='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-pairs826-closed/'
        previous=diagnostic.read_json(blob(prefix+'verification.json'))
        need(previous['complete'] and previous['contrast_status']=='diagnostic_only' and
             support.natural(diagnostic.read_json(blob(prefix+'owner.json'))),'known_reading')
        out=D/'Reviews/p8-pairs829-01'
        out.mkdir(exist_ok=False)
        need([q['span'] for q in P['pairs']]==[25,100,200,480],'fixed_roster')
        for q in P['pairs']:
            span=q['span']
            try:
                node='AQUA3060' if span in (25,200) else 'MINIPC'
                archives=[]
                readers=[]
                for name,pointer,rhash in q['archives']:
                    a=diagnostic.SealedWindows(D,name,pointer,support)
                    path=D/'Reviews/p8-full-cohort630-reading-01'/name/'case-reader-result.json'
                    record=support.ref(path)
                    need(record['sha256']==rhash,'full_reader_sha')
                    full=diagnostic.read_json(path.read_bytes())
                    account=full['accounting']
                    need(record==support.ref(path) and full['attempt_id']==name and not full['complete'] and
                         full['error'].strip().endswith('incomplete_capture_is_retained_but_not_scientifically_accepted_or_replayed')
                         and account['complete'] and account['quantity_settled'] and not account['new_reservations_created']
                         and account['pointer']==support.ref(a.pointer) and not a.status['positive_closed_Native_evidence_complete'],
                         'preserved_nonacceptance')
                    archives.append(a)
                    readers.append(record)
                result=paired.review(archives,span,'teacher',node,list(map(blob,q['prototypes'])),
                                     list(map(blob,q['actual'])),refs[span])
                result['full_reader_records']=readers
                runs=[]
                for run in result['runs']:
                    actor=run['actors']['native']
                    need(not run['producer_complete'] and run['process_closure_verified'] and
                         actor['execution']=='timeout' and actor['returncode']==1460 and not actor['natural'],'original_timeout')
                    runs.append(dict(attempt=run['attempt'],actors=run['actors'],
                                     coverage=run['coverage']['phases']))
                v['pairs'].append(dict(span=span,readers=readers,runs=runs,contrast_status=result['contrast_status'],
                       contrasts=result.get('contrasts',[]),full_diagnostic=support.save(out/f'span{span}.json',result)))
            except Exception:
                v['errors'].append(dict(span=span,error=traceback.format_exc()))
        ctx.declaration()
        v.update(complete=not v['errors'] and len(v['pairs'])==4,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
