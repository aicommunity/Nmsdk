"""Read new missing-window samples and combine counts without promoting old provenance."""
import json

def need(v,reason):
    if not v:raise ValueError('retained_main_window_audit_'+reason)

def corpus_rows(corpus):
    rows={}
    for row in [corpus['target'],*corpus['independent_test_foils'],*corpus['historical_matrix']]:
        if row['id']in rows:
            need(all(rows[row['id']][k]==row[k]for k in ('role','isi_s','expected_source_ticks')),'conflicting_corpus_id')
        else:rows[row['id']]=row
    return rows

def validate_scope(study,condition,partial):
    need(condition['kind']=='axone_retained_main_p6_continuation_condition' and
        study['kind']=='axone_retained_main_p6_continuation_observation' and study['schema_version']==1 and
        study['id']==condition['id']==partial['case_id'] and study['complete']is True and study['classification_evaluated']is True,'complete_new_study')
    need(all(study[k]is False for k in ('training_repeated','calibration_repeated','original_native_execution_verified','dynamic_checkpoint','classifier_accepted'))
        and study['original_runtime_uncertainty_preserved']is True,'original_unknown_scope')
    need(all(condition[k]is False for k in ('training_repeated','calibration_repeated','complete_old_windows_repeated',
        'original_native_execution_verified','dynamic_checkpoint','classifier_accepted')) and
        condition['original_runtime_uncertainty_preserved']is True and condition['reset_policy']=='cold_import_then_per_trial_reset' and
        condition['original_runtime_root']==partial['original_runtime_root']=='0af2f8e0f6a6b10e2d2a55b6dd1eed0965b0f49e','condition_scope')
    need(partial['analysis_complete']is True and partial['numeric_identity_audit_complete']is True and
        partial['native_execution_verified']is False and partial['complete_test_attested']is False and
        partial['classification_attested']is False and partial['original_runtime_provenance_status_unchanged']is True,'actual_partial_audit')
    planned=condition['windows'];index=study['index']
    need(len(index)==len(planned)==condition['maximum_new_presentations'] and
        study['actual_source_presentations']==study['complete_sample_windows']==len(index),'new_window_inventory')
    need([{k:r[k]for k in ('id','phase','corpus_id')}for r in planned]==partial['missing_windows'] and
        [(r['id'],r['phase'],r['corpus_id'],r['role'])for r in index]==
        [(r['id'],r['phase'],r['corpus_id'],r['role'])for r in planned],'exact_missing_window_order')
    need(partial['actual_windows']+len(index)==283 and condition['completed_calibration_windows']==17 and
        condition['threshold']==1. and partial['calibration']['state']=='NoMeasuredGap' and partial['calibration']['confirmed']is False,'unchanged_no_gap_calibration')
    need(study['original_native_manifest_sha256']==condition['original_native_pointer']['manifest_sha256'] and
        study['partial_analysis_manifest_sha256']==condition['partial_analysis_pointer']['manifest_sha256'] and
        study['cold_target_replay_equals_original_test0']is True,'original_lineage_and_replay_claim')

def packets(rows,key):
    result=[];onset=None
    for tick,row in enumerate(rows):
        need(row[key]in(0.,1.),'binary_physical_event')
        if row[key]==1. and onset is None:onset=tick
        if row[key]==0. and onset is not None:
            result.append(dict(onset_tick=onset,end_tick=tick,peak=1,right_censored=False));onset=None
    if onset is not None:result.append(dict(onset_tick=onset,end_tick=len(rows)-1,peak=1,right_censored=True))
    return result

def counts(observations):
    result=dict(TP=0,FP=0,FN=0,TN=0,target_trials_with_outside_spikes=0)
    for r in observations:
        need(type(r['target'])is bool and type(r['hit'])is bool,'boolean_classification_counts')
        result[('TP'if r['hit']else'FN')if r['target']else('FP'if r['hit']else'TN')]+=1
        result['target_trials_with_outside_spikes']+=int(bool(r['target_outside_spikes']))
    return result

def audit(folder,study,condition,partial,corpus,lock,codec,canonical,original_trials,progress=None):
    validate_scope(study,condition,partial);rows_by_id=corpus_rows(corpus)
    first=condition['completed_test_windows'];need(type(first)is int and 0<first<257,'original_test_prefix')
    expected=[];tests=[corpus['target'],*corpus['independent_test_foils']]
    for i in range(first,257):expected.append((f'test{i}','independent_Test',tests[i]['id'],tests[i]['role']))
    for i,row in enumerate(corpus['historical_matrix']):expected.append((f'historical{i}','historical_matrix',row['id'],row['role']))
    expected.append(('target-replay','cold_target_replay',corpus['target']['id'],corpus['target']['role']))
    need([(r['id'],r['phase'],r['corpus_id'],r['role'])for r in study['index']]==expected,'independently_reconstructed_tail')
    records={r['path']:r for r in study['artifacts']}
    need(len(records)==len(study['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*records},'artifact_inventory')
    for r in records.values():codec.payload(folder,r)
    def raw(name):
        names=[n for n in (name,name+'.zlib')if n in records];need(len(names)==1,'unique_payload_'+name)
        return codec.payload(folder,records[names[0]])
    need(json.loads(raw('condition.json'))==condition and json.loads(raw('corpus.json'))==corpus and
        json.loads(raw('partial-analysis.json'))==partial and json.loads(raw('pre-test-lock.json'))==lock,'unchanged_copied_inputs')
    need(json.loads(raw('cold-import-identity.json'))==lock['identity'] and lock['threshold']==condition['threshold']==1.,'cold_import_identity')
    archive_raw=raw('post-cal-archive.json')
    need(codec.sha(archive_raw)==condition['post_cal_archive']['raw_sha256'] and
        json.loads(archive_raw)['physical_identity']==lock['identity'],'post_cal_archive_binding')
    checked=[];seen=set(original_trials);previous=None
    for index in study['index']:
        for key in ('trace','observation','physical'):need(records.get(index[key]['path'])==index[key],'undeclared_window_payload')
        row=rows_by_id[index['corpus_id']];name=index['id'];phase=index['phase'];need(row['role']==index['role'],'actual_input_role')
        data=codec.payload(folder,index['trace']);observation=json.loads(codec.payload(folder,index['observation']))
        need(observation['run_id']==condition['id']+'/retained-v1/'+phase and observation['trial_id']==name,'new_trial_namespace')
        trial=(observation['run_id'],observation['trial_id']);need(trial not in seen,'reused_native_trial');seen.add(trial)
        measured,samples=codec.recognition(data,observation,row,canonical)
        physical=json.loads(codec.payload(folder,index['physical']));identity=physical['identity']
        need(identity==lock['identity'] and observation['model_before']==canonical(identity) and index['threshold']==1.,'frozen_model_changed')
        for key,digest in (('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
            typed=physical[key];need(typed['valid']is True and typed['diagnostics']==[]and
                canonical(typed['model'])==typed['sha256']==identity[digest]and typed==physical[key+'_after'],'within_window_identity_changed')
        need(codec.snapshot_threshold(physical['receiver_model_identity'])==1.,'threshold_changed')
        source=packets(samples,'source')
        need(len(source)==4 and all(18<=r['end_tick']-r['onset_tick']<=22 and not r['right_censored']for r in source),'original_complete_m4')
        need(physical['source_events']==source and physical['neuron_events']==packets(samples,'neuron_output') and
            physical['terminal_events']==[packets(samples,f'path{i}')for i in range(1,5)],'physical_events_not_primary_samples')
        if phase=='cold_target_replay':
            need(observation['begin']==0. and index['trace']['raw_sha256']==condition['original_test0_trace']['raw_sha256'],'replay_not_original_target_samples')
        else:
            need((previous is None and observation['begin']==0.)or(previous is not None and codec.equal(observation['begin'],previous+1/20000)),'new_segment_clock')
            previous=observation['end']
        measured.update(id=name,phase=phase,corpus_id=row['id'],threshold=1.,raw_sha256=index['trace']['raw_sha256'],
            observation_sha256=index['observation']['raw_sha256'],physical_sha256=index['physical']['raw_sha256'])
        checked.append(measured)
        if progress:progress(len(checked),len(study['index']))
    all_windows=partial['checked_windows']+checked
    test=[r for r in all_windows if r['phase']=='independent_Test'];history=[r for r in all_windows if r['phase']=='historical_matrix']
    need(len(all_windows)==283 and len(test)==257 and len(history)==8 and
        len({r['id']for r in all_windows})==283,'complete_composite_inventory')
    independent=counts(test);historical=counts(history)
    need(independent['TP']+independent['FN']==1 and independent['FP']+independent['TN']==256,'complete_independent_counts')
    return dict(sample_audit_complete=True,classification_counts_computed=True,new_windows=len(checked),new_samples=len(checked)*30001,
        composite_windows=283,composite_samples=283*30001,independent_counts=independent,historical_counts=historical,
        checked_new_windows=checked,original_unknown_runtime_windows=partial['actual_windows'],
        original_native_execution_verified=False,composite_native_execution_verified=False,
        classifier_accepted=False,diagnostic_evaluation=True,cold_target_replay_all_samples_equal=True,
        provenance_scope='New segment requires separate captured Native evidence; original prefix keeps its unknown runtime')
