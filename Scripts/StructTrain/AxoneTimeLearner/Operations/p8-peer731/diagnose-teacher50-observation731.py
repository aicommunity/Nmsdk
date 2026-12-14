"""Read the first failed teacher50 observation from sealed existing data only."""
from contextlib import redirect_stdout
import io
import itertools
from pathlib import Path
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control')
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer731-source-01'
OUT=D/'Reviews/p8-teacher50-observation731-01'
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_cohort_case_archive as contract
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_teacher50_existing_observation_diagnosis' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','new_claims_allowed','new_reservations_allowed')),
    'bounded_existing_data_only')
ctx=support.PeerControl(731,Path(__file__),P,source_files=8)
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/p8-teacher50-closed630/'


def shifted_onset_subsequences(source,events):
    """Descriptive candidates, never permission to discard an observed spike."""
    matches=[]
    if not 0<len(source)<=len(events)<=16:return matches
    for selected in itertools.combinations(range(len(events)),len(source)):
        offsets=[events[j]['onset_tick']-source[i]['onset_tick'] for i,j in enumerate(selected)]
        if len(set(offsets))==1 and offsets[0]>=0:
            matches.append(dict(selected_terminal_event_indices=list(selected),delay_ticks=offsets[0],
                other_terminal_event_indices=[j for j in range(len(events)) if j not in selected],
                only_onsets_compared=True,packet_preservation_attested=False))
    return matches


def worker():
    result=dict(complete=False,Native_executed=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,training_replayed=False,causal_explanation_established=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        # The immutable simulator SDK predates these scientific readers.
        # Install the same explicitly qualified closure used by actual630.
        import p8_cohort_independent_reading as loader
        context=C/'p8-reader607-context-frozen-01'
        proof=support.read(context/'verification.json');closed=support.read(context/'owner.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            proof['source_files']==19 and support.natural(closed),'actual_closed19module_context607')
        loader.load_reader_context(context/'modules',proof['records'])
        from p8_scientific_artifact_reading import Study
        from p8_scientific_dense_reading import read_window,same_events
        sealer=support.load('teacher731_sealer',OWN/'Seal-Server15Attempt.py');cases=[]
        for method in ('plastic','frozen'):
            attempt='p8-local596-n8-span50-r01-hetero-teacher-'+method+'-01'
            primary=D/'NativeChecks'/attempt
            previous=D/'Reviews/p8-full-cohort630-reading-01'/attempt/'case-reader-result.json'
            support.need(previous.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                RAW+method+'/reading/case-reader-result.json') and support.read(previous)['complete'] is True,
                'exact_existing_complete_case_reading')
            pointer=D/'Seals'/attempt/'pointer.archive.json'
            support.need(pointer.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+method+'/pointer.archive.json'),
                'same_exact_preexisting_pointer')
            args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                maximum_bytes=8*1024**3,maximum_files=50000,verify_pointer=pointer)
            with redirect_stdout(io.StringIO()):sealer.verify(args)
            status=contract.terminal(primary)
            support.need(status['positive_closed_Native_evidence_complete'] is True,'actual_positive_closed_execution_and_capture')
            condition=support.read(primary/'inputs/runtime-case.json')
            study=Study(primary/'native-gate/native/P8ScientificTrainCal')
            support.need(study.json('case.json',maximum=16*1024**2)==condition,'same_actual_scientific_condition')
            report=study.json('training-report.json',maximum=16*1024**2)
            references=study.json('training-windows.json',maximum=16*1024**2)['windows']
            support.need(len(references)==1 and references[0]==study.named('train0.json'),'one_original_failed_training_window')
            window=study.json('train0.json',maximum=16*1024**2)
            target=condition['training_binding']['receiver_targets'][0]
            checked=read_window(study.root,window['traces'],['R01'],target['original_row']['expected_source_ticks'])
            same_events(checked['source_events'],window['source_events'])
            terminals=checked['receivers'][0]['terminal_events']
            # Native Finish serializes only the prefix ending in the first
            # rejected terminal. The dense trace independently retains all4.
            support.need(1<=len(window['terminal_events'])<=4,'original_serialized_native_prefix')
            for actual,saved in zip(terminals,window['terminal_events']):same_events(actual,saved)
            session=report['receivers'][0]['training_at_closed_session']
            support.need(session['state']=='InvalidObservation' and session['training_complete'] is False and
                session['learning_presentations']==0 and session['edit_journal']==[],'actual_prelearning_terminal_failure')
            diagnosis=dict(case_id=condition['id'],attempt_id=attempt,method=method,
                native_training_state=session['state'],native_training_reason=session['reason'],
                complete_physical_windows=session['complete_physical_windows'],valid_observations=session['completed_observations'],
                learning_presentations=session['learning_presentations'],journal_entries=len(session['journal']),
                delay_edits=len(session['edit_journal']),window_purpose=window['purpose'],input_index=window['input_index'],
                capture_complete=window['capture_complete'],packet_preserved=window['packet_preserved'],
                native_capture_reasons=window['reasons'],source_events=checked['source_events'],
                all_four_actual_terminal_events=terminals,serialized_native_terminal_channels=len(window['terminal_events']),
                actual_terminal_packet_counts=[len(v) for v in terminals],
                declared_initial_delay_ticks=condition['training_binding']['physical_and_algorithm_parameters']['initial_delay_ticks'],
                onset_only_constant_shift_subsequences=[shifted_onset_subsequences(checked['source_events'],events) for events in terminals],
                dense_scalars_read=checked['scalars'],all_dense_scalars_read=checked['every_dense_scalar_read'],
                observation=window['evidence']['observation'],
                causal_explanation_established=False,events_discarded_or_data_modified=False,
                independent_Test_performed=False,models_executed=False)
            directory=OUT/method;directory.mkdir(exist_ok=False)
            support.save(directory/'diagnosis.json',diagnosis)
            with redirect_stdout(io.StringIO()):sealer.verify(args)
            support.need(contract.terminal(primary)==status,'whole_archive_status_unchanged_after_diagnosis')
            cases.append(diagnosis)
        support.need(all(support.record(context/'modules'/name)==record for name,record in proof['records'].items()),
            'all19_frozen_reader_bytes_unchanged')
        result.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            qualified_reader_modules=19,reader_context_proof=support.ref(context/'verification.json'),
            diagnoses=[support.ref(OUT/method/'diagnosis.json') for method in ('plastic','frozen')],
            same_actual_source_events=cases[0]['source_events']==cases[1]['source_events'],
            same_actual_terminal_events=cases[0]['all_four_actual_terminal_events']==cases[1]['all_four_actual_terminal_events'],
            same_native_failure_reason=cases[0]['native_training_reason']==cases[1]['native_training_reason'],
            archives_unchanged=True)
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
