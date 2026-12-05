"""Audit a retained prefix without promoting it to complete Test or Native proof."""
import json,math,re

def need(v,reason):
    if not v:raise ValueError('partial_main_evaluation_'+reason)

def window_plan(corpus,calibration):
    need(len(corpus['calibration_foils'])==16 and len(corpus['independent_test_foils'])==256 and
        len(corpus['historical_matrix'])==8,'original_corpus')
    refs=calibration['external_observation_index'];need(len(refs)in(17,34,51),'complete_calibration_required')
    trials=[corpus['target'],*corpus['calibration_foils']];plan=[]
    for i,ref in enumerate(refs):
        phase=('Characterization','Candidate','Confirmation')[i//17]
        need(ref['id']==f'cal{i}'and ref['purpose']==phase,'calibration_reference_order')
        plan.append(dict(id=f'cal{i}',phase=phase,row=trials[i%17]))
    plan += [dict(id=f'test{i}',phase='independent_Test',row=row)for i,row in enumerate([corpus['target'],*corpus['independent_test_foils']])]
    plan += [dict(id=f'historical{i}',phase='historical_matrix',row=row)for i,row in enumerate(corpus['historical_matrix'])]
    plan.append(dict(id='target-replay',phase='cold_target_replay',row=corpus['target']))
    return plan

def retained_prefix(plan,ids):
    need(type(ids)is list and len(ids)==len(set(ids)),'unique_window_ids')
    wanted=[r['id']for r in plan];present=set(ids)
    need(present<=set(wanted),'unknown_window')
    ordered=[name for name in wanted if name in present]
    need(ordered==wanted[:len(ordered)],'retained_windows_must_form_original_prefix')
    cal=sum(r['phase']in('Characterization','Candidate','Confirmation')for r in plan)
    need(cal<len(ordered)<len(wanted),'partial_prefix_after_complete_calibration_required')
    return plan[:len(ordered)],plan[len(ordered):]

def audit(folder,packets,corpus,calibration,imported,lock,codec,checker,canonical,progress=None):
    plan=window_plan(corpus,calibration);lookup={p['id']:p for p in packets}
    need(len(lookup)==len(packets),'duplicate_packet_record')
    selected,missing=retained_prefix(plan,list(lookup));checked=[];cal=[];seen=set();baseline=None
    clocks={'cal':None,'test':None};snapshots={};first_target=None
    for expected in selected:
        name=expected['id'];packet=lookup[name];row=expected['row'];phase=expected['phase']
        raw=codec.payload(folder,packet['trace']);observation=json.loads(codec.payload(folder,packet['observation']))
        measured,rows=codec.recognition(raw,observation,row,canonical)
        trial=(observation['run_id'],observation['trial_id']);need(trial not in seen,'duplicate_native_trial');seen.add(trial)
        starts=[];ends=[];high=False
        for i,sample in enumerate(rows):
            if sample['source']==1. and not high:starts.append(i)
            if sample['source']==0. and high:ends.append(i)
            high=sample['source']==1.
        need(rows[0]['source']==rows[-1]['source']==0. and len(starts)==len(ends)==4 and
            all(abs(b-a-20)<=2 for a,b in zip(starts,ends)),'complete_original_four_pulses')
        physical=json.loads(codec.payload(folder,packet['physical']));identity=physical['identity']
        for key,digest in(('tree_model_identity','tree_sha256'),('receiver_model_identity','receiver_sha256')):
            typed=physical[key]
            need(typed['valid']is True and typed['diagnostics']==[]and canonical(typed['model'])==typed['sha256']==identity[digest]
                and typed==physical[key+'_after'],'within_window_identity_changed')
        protected=codec.protected_receiver(physical['receiver_model_identity']);threshold=codec.snapshot_threshold(physical['receiver_model_identity'])
        need(math.isfinite(threshold),'finite_threshold');snapshots[threshold]=physical['receiver_model_identity']
        if baseline is None:
            baseline=protected;need(identity==imported and threshold==1.,'initial_model_not_original_import')
        need(protected==baseline and identity['tree_sha256']==imported['tree_sha256']and identity['source']==imported['source']and
            identity['paths']==imported['paths']and identity['frequency_hz']==20000 and
            identity['root_order']==['DatasetMatrix','Axon','Neuron'],'unowned_graph_change')
        need(observation['model_before']==canonical(identity),'observed_revision')
        is_cal=phase in('Characterization','Candidate','Confirmation');clock='cal'if is_cal else'test'
        if phase=='cold_target_replay':
            need(first_target is not None and raw==first_target and observation['begin']==0.,'cold_replay')
        else:
            previous=clocks[clock]
            need((previous is None and observation['begin']==0.)or(previous is not None and
                codec.equal(observation['begin'],previous+1/20000)),'presentation_clock')
            clocks[clock]=observation['end']
        measured.update(id=name,phase=phase,threshold=threshold,raw_sha256=packet['trace']['raw_sha256'],
            observation_sha256=packet['observation']['raw_sha256'],physical_sha256=packet['physical']['raw_sha256'])
        if is_cal:
            journal=calibration['external_observation_index'][len(cal)]
            need(journal['id']==name and journal['purpose']==phase and journal['threshold']==threshold and
                journal['observation_sha256']==canonical(observation),'calibration_journal_not_actual_observation')
            cal.append(measured)
        else:
            need(identity==lock['identity']and threshold==lock['threshold'],'post_calibration_model_not_frozen')
            if name=='test0':first_target=raw
        checked.append(measured)
        if progress:progress(len(checked),len(selected))
    calibration_result=checker.audit_calibration(calibration,cal,lock['threshold'])
    if calibration_result['confirmed']or calibration_result['state']!='NoMeasuredGap':
        edit=calibration['threshold_edit']
        need(edit['before']==snapshots[1.]and edit['after']==snapshots[lock['threshold']]and
            codec.protected_receiver(edit['before'])==codec.protected_receiver(edit['after']),'calibration_changed_other_physics')
    return dict(kind='axone_retained_partial_window_numeric_identity_audit',numeric_identity_audit_complete=True,
        actual_windows=len(checked),actual_samples=len(checked)*30001,calibration=calibration_result,
        checked_windows=checked,missing_windows=[dict(id=r['id'],phase=r['phase'],corpus_id=r['row']['id'])for r in missing],
        complete_test_attested=False,native_execution_verified=False,classification_attested=False,
        original_runtime_provenance_status_unchanged=True,ledger_reconstruction_declared=True,
        scope='Every retained prefix sample and identity; no successful Native or complete Test attestation')
