"""Qualify individual-window diagnostics on four previously read sealed windows."""
from pathlib import Path
import sys, traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer808-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_individual_windows808' and P['node']=='AQUA3060' and
     P['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=900) and
     P['indices']==[0,19,59] and all(P[k] is False for k in ('Native_allowed','models_allowed',
        'new_claims_allowed','new_tickets_allowed','partial_classification_allowed')),'qualification_only')
ctx=support.PeerControl(808,Path(__file__),P,source_files=8)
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
        tr=diagnostic.SealedWindows(D,*P['train'],support)
        ev=diagnostic.SealedWindows(D,*P['evaluation'],support)
        cfg=diagnostic.read_json(tr.raw('native-gate/native/P8ScientificTrainCal/case.json'))['training_binding']
        target,=cfg['receiver_targets']
        row=target['original_row']
        need(cfg['frequency_hz']==20000 and cfg['span_ms']==50 and row['id']=='matrix_7','train_source')
        train=tr.window('Train',0,dict(end_tick=cfg['end_tick'],source_ticks=row['expected_source_ticks'],
                                      sample_id=row['id']),local=True)
        v['observations'].append(train)
        need(train['terminal_counts']==[5]*4 and train['train_prefix']['serialized_native_terminal_channels']==1
             and train['train_prefix']['packet_preserved'] is False,'known_train_50')
        raw=ev.raw('native-gate/native-inputs/P8_evaluation_phase_packet')
        request=diagnostic.read_json(raw.splitlines()[1])['request']
        need(request['phase']=='IndependentTest' and request['frequency_hz']==20000 and
             request['first_ordinal']==0 and len(request['trials'])==257,'full_packet')
        for index in P['indices']:
            item=ev.window('IndependentTest',index,request['trials'][index])
            v['observations'].append(item)
            need(item['output_events']==1 and item['terminal_counts']==([5]*4 if index==19 else [4]*4),
                 'known_25_'+str(index))
        def rejected(name,action,reason):
            try:action()
            except ValueError as e:
                need(reason in str(e),'unexpected_failure_'+str(e))
                v['negative_controls'].append(name)
            else:raise ValueError('accepted_'+name)
        from p8_scientific_parent_reading import training_terminal_prefix
        raw_train=diagnostic.expand(tr.raw('native-gate/native/P8ScientificTrainCal/train0.json.zlib'))
        source=raw_train['source_events']
        rejected('short_positive',lambda:training_terminal_prefix([source]*4,[source],source,
                 packet_preserved=True,reasons=[]),'full_positive_training_terminal_roster')
        rejected('premature_stop',lambda:training_terminal_prefix([source]*4,[source],source,
                 packet_preserved=False,reasons=raw_train['reasons']),'negative_prefix_ends_at_first')
        block=ev.raw('native-gate/native/P8ScientificEvaluation/IndependentTest_19.json.zlib')
        rejected('truncated',lambda:diagnostic.expand(block[:-1]),'json_frame')
        rejected('trailing',lambda:diagnostic.expand(block+b'x'),'json_frame')
        rejected('untrusted_pointer',lambda:diagnostic.SealedWindows(D,P['evaluation'][0],'0'*64,support),'pinned_pointer')
        wrong=dict(request['trials'][0])
        wrong['source_ticks']=[wrong['source_ticks'][0]+1,*wrong['source_ticks'][1:]]
        rejected('changed_stimulus',lambda:ev.window('IndependentTest',0,wrong),'actual_M4_source_onsets')
        v.update(selected_files=[len(x.verify_after()) for x in (tr,ev)])
        ctx.declaration()
        v.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'])
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
