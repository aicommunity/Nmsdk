"""Count and read complete archived Evaluation windows without scoring incomplete panels."""
from pathlib import Path
from types import SimpleNamespace
from contextlib import redirect_stdout
import io,sys,traceback,collections
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer848-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_partial848' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'archives_only')
ctx=support.PeerControl(848,Path(__file__),P,source_files=12)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p8-partial848-01'


def worker():
    v=dict(complete=False,models_executed=False,classification_evaluated=False,
           full_P8_accepted=False,automatic_retry=False,cases=[],errors={})
    try:
        own,_=ctx.declaration()
        import p8_cohort_independent_reading as context_reader
        folder=support.C/'p8-reader607-context-frozen-01'
        need(support.record(folder/'verification.json')['sha256']==P['context_proof'] and
             support.record(folder/'owner.json')['sha256']==P['context_owner'] and
             support.natural(support.read(folder/'owner.json')),'context')
        context_reader.load_reader_context(folder/'modules',support.read(folder/'verification.json')['records'])
        import p8_frozen_evaluation_archive as contract
        import p8_sealed_window_diagnostic as diagnostic
        import p8_window_coverage as coverage
        from p8_peer_closed_transport import closed_actor
        sealer=support.load('partial848_sealer',OWN/'Seal-Server15Attempt.py')
        OUT.mkdir(exist_ok=False)
        for key,pin in P['cases'].items():
            try:
                a=diagnostic.SealedWindows(D,key,pin['pointer'],support)
                args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                    maximum_files=50000,maximum_bytes=8*1024**3,verify_pointer=a.pointer)
                with redirect_stdout(io.StringIO()):sealer.verify(args)
                prior=D/'Reviews/p8-full-frozen-evaluation629-reading-01'/key/'case-reader-result.json'
                need(support.record(prior)['sha256']==pin['prior'],'prior_pin')
                old=support.read(prior)
                need(not old['complete'] and old['accounting']['quantity_settled'] and
                     old['accounting']['pointer']==support.ref(a.pointer),'negative_and_accounted')
                status=contract.terminal(a.root)
                need(status==a.status and status['original_native_startup_proven'] and
                     not status['positive_closed_Native_evidence_complete'] and not status['complete'],'closed_negative')
                bound=contract.bindings(a.root/'cohort-binding.json')['cases'][key]
                actors={}
                for role,sub,limits in [('owner','owned-job',contract.OWNER_LIMITS),
                                        ('native','native-gate/process',contract.NATIVE_LIMITS)]:
                    result=closed_actor(a.root/sub,contract.actor_expected(bound[role+'_identity']),limits)
                    r=result['result']
                    need(not result['natural_success'] and result['reported_peak_within_budget'] and
                         not r['descendants_terminated'],'original_closed')
                    actors[role]=dict(pid=result['identity']['pid'],creation_filetime=result['identity']['creation_filetime'],
                        execution=r['execution'],exit=r['returncode'],wall_seconds=r['wall_seconds'],closed=r['all_processes_closed'])
                need(actors['native']['exit']==1460 and actors['native']['execution']=='timeout' and
                     actors['owner']['exit']==1,'declared_timeouts_only')
                inputs=bound['admission']['data_inputs']
                need(len(inputs)==5 and len(set(t['name'] for t in inputs))==5,'five_inputs')
                for t in inputs:
                    name='native-gate/native-inputs/'+t['name']
                    a.member(name)
                    need(a.used[name]=={k:t[k] for k in ('bytes','sha256')},'exact_admitted_input')
                byte_audit=coverage.audit(a,evaluation=True)
                lines=a.raw('native-gate/native-inputs/P8_evaluation_phase_packet').splitlines()
                summary={};details=[]
                for line,(phase,q) in zip(lines[1:],byte_audit['phases'].items(),strict=True):
                    trials=diagnostic.read_json(line)['request']['trials']
                    counts=collections.Counter();spikes=collections.Counter()
                    for lo,hi,state in q['ranges_inclusive']:
                        if state!='byte_verified':continue
                        for i in range(lo,hi+1):
                            row=a.window(phase,i,trials[i])
                            details.append(row)
                            counts[tuple(row['terminal_counts'])]+=1
                            spikes[row['output_events']]+=1
                    need(sum(counts.values())==q['byte_verified'],'all_complete_windows')
                    summary[phase]=dict(terminal_counts=[dict(counts=list(k),windows=x) for k,x in sorted(counts.items())],
                                        output_multiplicity=dict(spikes))
                detail=support.save(OUT/(key+'.json'),dict(rows=details,classification_evaluated=False))
                with redirect_stdout(io.StringIO()):sealer.verify(args)
                v['cases'].append(dict(attempt=key,actors=actors,coverage=byte_audit,diagnostics=summary,detail=detail,
                    selected_files=len(a.verify_after()),quantity_settled=True,whole_case_accepted=False))
            except Exception:v['errors'][key]=traceback.format_exc()
        ctx.declaration()
        v['complete']=not v['errors'] and len(v['cases'])==len(P['cases'])>0
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
