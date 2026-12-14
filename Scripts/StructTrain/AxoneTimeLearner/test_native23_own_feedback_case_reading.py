"""Synthetic serialized integration cases; the builder never calculates neurons."""
import copy
import math
import struct
import unittest

from native23_own_feedback_case_reading import CASES, MEMBRANES, RULE, audit_case, pulses, delay_paths, declared_paths
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest


def typed(value):
    return dict(binding=False,data=dict(type='binary64',value=struct.pack('>d',value).hex()))


def snapshot(nodes):
    model = dict(schema_version=1,nodes=nodes)
    return dict(valid=True,diagnostics=[],model=model,sha256=digest(model))


def tree(ticks):
    nodes = [dict(path='$',parameters={})]
    for rid,pair in delay_paths(len(ticks)).items():
        for path,value in zip(pair,ticks[rid]):
            nodes.append(dict(path=path,parameters={'DelayTime':typed(value/2000.)}))
            nodes.append(dict(path=path[:-1]+'2',parameters={'DelayTime':typed(.002)}))
    return snapshot(nodes)


def receiver(active,rid='r1',joint=False):
    nodes = [dict(path='$',parameters={})]
    nodes += [dict(path='$.'+p,parameters={'FeedbackGain':typed(.02 if active else 2.)}) for p in MEMBRANES]
    nodes += [dict(path='$.LTZone',parameters={'Threshold':typed(.0035 if active else 1.)})]
    result=snapshot(nodes)
    ids=[p['id'] for p in declared_paths(rid,joint)]
    result['model']['stimulus_ports']=[dict(id=value,property='Input') for value in ids]
    result['model']['bindings']=[dict(source=value,destination='$.Dendrite'+str(i+1)+'_1.ExcSynapse1.Input')
                               for i,value in enumerate(ids)]
    result['sha256']=digest(result['model'])
    return result


def descriptor(rid,ticks,active):
    parameters = {k:typed(v) for k,v in (('Amplitude',1.),('PulseLength',.001),('FrequencyDeviation',0.))}
    parameters.update({k:dict(binding=False,data=dict(type='boolean',value=False)) for k in ('UseTransitSignal','UsePatternOutput')})
    return dict(kind='axone_external_probe_model',schema_version=1,frequency_hz=2000,
        source=dict(nodes=[dict(path='$',**{'class':'NPulseGeneratorTransit'},frequency_hz='2000',parameters=parameters)]),
        tree_sha256=tree(ticks)['sha256'],receiver_sha256=receiver(active,rid)['sha256'],
        paths=declared_paths(rid),
        root_order=['DatasetMatrix','Axon','Neuron']+(['TrainingReceiver2'] if len(ticks)==2 else []))


def pulse(rows,column,ticks):
    for tick in ticks:
        rows[tick][column] = rows[tick+1][column] = 1.


def edges(ticks):
    return [dict(onset_tick=t,end_tick=t+2,peak=1.,right_censored=False) for t in ticks]


def signals(n,actor,emit):
    rid = 'r'+str(actor+1);source=[20,180 if rid=='r1' else 160]
    arrival=[t+2 for t in source];origin=[t+11 for t in source] if emit else []
    rows=[[float(t),t/2000.,*([0.]*(10+n))] for t in range(601)]
    pulse(rows,2,source)
    for col in (3,4):pulse(rows,col,arrival)
    for col in (8,9+actor,9+n):pulse(rows,col,origin)
    for col in (10+n,11+n):pulse(rows,col,[t+4 for t in origin])
    if n==2 and emit:pulse(rows,9+(1-actor),[t+14 for t in source])
    for t in arrival:
        rows[t][5]=.001;rows[t][6]=.002
    for t in origin:rows[t][7]=.004
    return rows,source,arrival,[t+4 for t in origin]


def analytic_events(arrival,feedback):
    """Closed-form sums over earlier edges, independent of per-sample recurrence."""
    tau,lr = .02,.005;lead=.15;events=[];sums=[0.,0.]
    for tick in sorted(set(arrival+feedback)):
        time=tick/2000.;a=tick in arrival;f=tick in feedback
        ages_a=[(tick-t)/2000./tau for t in arrival if t<tick]
        ages_f=[(tick-t)/2000./tau for t in feedback if t<tick]
        before=dict(time=time,arrival=sum(math.exp(-x) for x in ages_a),
            arrival_age=sum(x*math.exp(-x) for x in ages_a),feedback=sum(math.exp(-x) for x in ages_f),
            feedback_age=sum(x*math.exp(-x) for x in ages_f))
        delta=lr*((before['arrival_age']-lead*before['arrival'] if f else 0.)-
                  (before['feedback_age']+lead*before['feedback'] if a else 0.)-(lead if a and f else 0.))
        after=dict(before,arrival=before['arrival']+int(a),feedback=before['feedback']+int(f))
        for path in range(2):
            events.append(dict(tick=tick,time=time,path=path,arrival_edge=a,feedback_edge=f,
                               before=dict(before),after=dict(after),delay_increment_s=delta))
            sums[path]+=delta
    return events,sums


def fixture(case_name,emit=None):
    n,active=CASES[case_name];emit=active if emit is None else emit;ids=['r'+str(i+1) for i in range(n)]
    ticks={r:[4 if r=='r1' else 14,4] for r in ids};latent={r:list(map(float,v)) for r,v in ticks.items()}
    epoch={r:0 for r in ids};local={r:0 for r in ids};descriptors={r:descriptor(r,ticks,active) for r in ids}
    revision={r:digest(descriptors[r]) for r in ids}
    values={'prepared-archive.json':{}}
    if n==2:values.update({name:{} for name in ('binding-attach2-before-archive.json','binding-attach2-after-archive.json','binding-attach2-report.json')})
    csvs={}
    profiles=[dict(receiver_id=r,threshold=.0035 if active else 1.,
                   membrane_feedback_gains=[dict(path=p,value=.02 if active else 2.) for p in MEMBRANES]) for r in ids]
    values['receiver-activity-control.json']=dict(kind='axone_receiver_activity_engineering_control',schema_version=1,
        active_control=active,potential_units='arbitrary_model_units',frequency_hz=2000,end_tick=600,source_M=2,
        teacher_added=False,whole_burst_criterion_changed=False,full_P8_accepted=False,physical_profiles=profiles)
    training={r:dict(kind='axone_local_training_attempt',run_id='own_feedback_control_'+r,
        actual_presentations=6,completed_observations=6,complete_physical_windows=6,frequency_hz=2000,
        window_end_tick=600,maximum_delay_ticks=1200,source_isi_s=[.01,.08 if r=='r1' else .07],
        plasticity_enabled=True,feedback_context={'mode':'receiver_activity'},feedback_event_threshold=.5,
        rules=[dict(RULE),dict(RULE)],journal=[],edit_journal=[],peer_transitions=[],classification_evaluated=False,
        state='OutsideTolerance') for r in ids}
    report=dict(kind='axone_arbor_interleaved_training',schema_version=1,run_id='own_feedback_control',phase='Complete',
        training_complete=True,fresh_joint_pattern_readouts_complete=True,original_reference_barrier_complete=True,
        training_helpers_removed=True,receiver_training_count=n,all_physical_receivers=n,initialized_sessions=n,
        recovery_required=False,sessions_restarted=False,references_recaptured=False,source_packet_split=False,
        shared_plasticity=False,classifier_accepted=False,full_P8_accepted=False,physical_steps_performed_by_coordinator=0,
        independent_Cal_Test_required=True,closed_training_cohort={'sessions':[]},
        cohort=dict(sessions=[dict(receiver_id=r,stage='before_detach',training=training[r]) for r in ids],
                    feedback_attachments=[dict(mode='receiver_activity',teacher_added=False) for _ in ids]),
        presentations=[],private_steps=[],joint_readouts=[],receiver_activity_events=[])
    schedule=[(r,'CapturingReferences') for _ in range(2) for r in ids]
    schedule += [(r,'LocalPlasticity') for r in ids]
    schedule += [(r,p) for r in ids for p in ('LocalPlasticity','FinalVerification','FinalVerification')]
    last_changed={}
    for ordinal,(rid,purpose) in enumerate(schedule):
        rows,source,arrival,feedback=signals(n,ids.index(rid),emit);stem='interleaved_window'+str(ordinal)
        desc=descriptor(rid,ticks,active);need_revision=digest(desc)
        if need_revision!=revision[rid]:raise AssertionError('fixture peer adoption')
        descriptors[rid]=desc
        k=len(training[rid]['journal']);run='own_feedback_control_'+rid;trial='local-presentation'+str(k)
        events,increments=analytic_events(arrival,feedback) if purpose=='LocalPlasticity' else ([],[0.,0.])
        journal=dict(purpose=purpose,raw_complete=True,run_id=run,trial_id=trial,somatic_assignment_valid=True,
                     model_revision=revision[rid],epoch=epoch[rid],local_events=events)
        training[rid]['journal'].append(journal)
        report['presentations'].append(dict(receiver_id=rid,purpose=purpose,run_id=run,trial_id=trial,
            before_reference_barrier=ordinal<2*n,capture_complete=True,packet_preserved=True,observation_valid=True))
        values[stem+'.json']=dict(kind='axone_external_probe_check',schema_version=1,capture_complete=True,packet_preserved=True,
            tree_model_identity=tree(ticks),receiver_model_identity=receiver(active,rid),identity=desc,source_onset_ticks=source,
            terminal_onset_ticks=[arrival,arrival],evidence=dict(current_base_revision=revision[rid],
                prepared=dict(routing='axone_full_burst',selected_input_index=None,base_model_revision=revision[rid],
                              effective_model_revision=revision[rid],model_epoch=epoch[rid]),
                observation=dict(specification=dict(run_id=run,trial_id=trial),sample_count=601,complete=True,valid=True)))
        csvs[stem+'.csv']=rows
        if purpose=='LocalPlasticity':
            before_ticks=list(ticks[rid]);before_latent=list(latent[rid]);old_epoch=epoch[rid];old_revision=revision[rid]
            unbounded=latent[rid][0]+increments[0]*2000.
            latent[rid][0]=min(max(unbounded,1.),1200.);ticks[rid][0]=math.floor(latent[rid][0]+.5)
            changed=ticks[rid]!=before_ticks;last_changed[rid]=changed;epoch[rid]+=int(changed);local[rid]+=1
            revision[rid]=digest(descriptor(rid,ticks,active))
            training[rid]['edit_journal'].append(dict(learning_presentation=local[rid],plasticity_enabled=True,
                before_ticks=before_ticks,before_latent_ticks=before_latent,increments_s=increments,before_epoch=old_epoch,
                before_revision=old_revision,proposed_ticks=list(ticks[rid]),after_ticks=list(ticks[rid]),
                proposed_latent_ticks=list(latent[rid]),latent_ticks=list(latent[rid]),
                clipped_paths=[0] if unbounded!=latent[rid][0] else [],changed=changed,resulting_epoch=epoch[rid],
                resulting_revision=revision[rid]))
        if (purpose=='LocalPlasticity' and local[rid]==1) or (purpose=='FinalVerification' and k==5):
            report['private_steps'].append(dict(receiver_id=rid,step_serial=str(len(report['private_steps'])+1),
                actual_actor_presentations=1 if local[rid]==1 else 3,peer_transitions_applied=n-1,
                tree_changed=last_changed[rid],receiving_bank_changed=False,whole_retained_context_verified=True,
                fractional_delays_reinitialized=False,peer_algorithms_restarted=False,references_recaptured=False,
                shared_edit_authorized=False,source_packet_split=False))
            for peer in ids:
                if peer==rid:continue
                old=revision[peer];updated=copy.deepcopy(descriptors[peer]);updated['tree_sha256']=tree(ticks)['sha256']
                revision[peer]=digest(updated)
                training[peer]['peer_transitions'].append(dict(before_revision=old,after_revision=revision[peer],
                    own_epoch=epoch[peer],local_epochs=local[peer],latent_ticks=list(latent[peer]),
                    references_recaptured=False,learning_restarted=False,certificate_rewritten=False))
    for rid in ids:
        training[rid].update(current_model_revision=revision[rid],model_epoch=epoch[rid])
        report['receiver_activity_events'].append(dict(receiver_id=rid,origin_events=12 if emit else 0,
                                                       delivered_events=[12,12] if emit else [0,0]))
    for packet,rid in enumerate(ids):
        source=[20,180 if packet==0 else 160];arrival=[t+2 for t in source];out=[t+11 for t in source] if emit else []
        rows=[[float(t),t/2000.,*([0.]*(1+6*n))] for t in range(601)]
        pulse(rows,2,source)
        recipients=[]
        for i,r in enumerate(ids):
            for col in (3+6*i,4+6*i):pulse(rows,col,arrival)
            pulse(rows,8+6*i,out)
            recipients.append(dict(id=r,model_before=receiver(active,r,True),model_after=receiver(active,r,True),
                                   terminal_events=[edges(arrival),edges(arrival)],neuron_events=edges(out)))
        stem='interleaved_joint'+str(packet)
        values[stem+'.json']=dict(kind='axone_arbor_readout_check',schema_version=1,capture_complete=True,
            samples=601,reasons=[],training_performed=False,classification_attested=False,tree_before=tree(ticks),
            tree_after=tree(ticks),source_events=edges(source),receivers=recipients,
            bindings=dict(dataset='DatasetMatrix',tree='Axon',receivers=[dict(id=r,paths=declared_paths(r,True),
                receiver='Neuron' if r=='r1' else 'TrainingReceiver2') for r in ids]),
            stimulus=dict(run_id='own_feedback_control_joint',trial_id='packet_'+str(packet),frequency_hz=2000,
                end_tick=600,maximum_samples=200001,source_isi_s=[.01,.08 if packet==0 else .07],expected_source_ticks=source,
                amplitude=1.,pulse_width_s=.001,begin_s=0.,end_s=.3))
        csvs[stem+'.csv']=rows
        report['joint_readouts'].append(dict(packet_receiver_id=rid,run_id='own_feedback_control_joint',
            trial_id='packet_'+str(packet),samples=601,observed_receivers=n,capture_complete=True,classifier_accepted=False))
    values['interleaved-training.json']=report
    return values,csvs


class OwnFeedbackCaseCompositionTests(unittest.TestCase):
    def audit(self,case,values,csvs):
        return audit_case(case,list(values)+list(csvs),values.__getitem__,csvs.__getitem__)

    def test_quiet_two_receivers_preserve_zero_physical_updates(self):
        case=next(iter(CASES));v,c=fixture(case);out=self.audit(case,v,c)
        self.assertTrue(out['all_control_expectations_met'])
        self.assertEqual(out['samples_read'],14*601)
        self.assertEqual(out['final_delay_ticks'],{'r1':[4,4],'r2':[14,4]})

    def test_active_one_and_two_use_real_layout_and_physical_edit_images(self):
        for case in list(CASES)[1:]:
            v,c=fixture(case);out=self.audit(case,v,c)
            self.assertNotEqual(v['interleaved_window0.json']['receiver_model_identity']['sha256'],
                                v['interleaved_joint0.json']['receivers'][0]['model_before']['sha256'])
            self.assertTrue(out['all_control_expectations_met'])
            self.assertTrue(all(m['changed']>0 for m in out['measured'].values()))
            self.assertTrue(all(t[-1]==4 for t in out['final_delay_ticks'].values()))

    def test_active_control_without_measured_feedback_is_retained_negative(self):
        case=list(CASES)[1];v,c=fixture(case,emit=False);out=self.audit(case,v,c)
        self.assertTrue(out['complete'])
        self.assertFalse(out['all_control_expectations_met'])
        self.assertFalse(out['classification_evaluated'])

    def test_missing_extra_or_fake_padded_columns_reject(self):
        case=list(CASES)[1]
        for mode in ('missing','extra','padding'):
            v,c=fixture(case)
            if mode=='missing':del v['interleaved_window1.json']
            elif mode=='extra':v['invented.json']={}
            else:c['interleaved_window0.csv']=[row+[0.] for row in c['interleaved_window0.csv']]
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.audit(case,v,c)

    def test_profile_teacher_gain_or_threshold_substitution_reject(self):
        case=list(CASES)[1]
        for mode in ('teacher','gain','threshold'):
            v,c=fixture(case);p=v['receiver-activity-control.json']
            if mode=='teacher':p['teacher_added']=True
            elif mode=='gain':p['physical_profiles'][0]['membrane_feedback_gains'][0]['value']=2.
            else:p['physical_profiles'][0]['threshold']=1.
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.audit(case,v,c)

    def test_physical_delay_readback_cannot_be_forged_by_valid_rehash(self):
        case=next(iter(CASES));v,c=fixture(case)
        doc=v['interleaved_window1.json'];s=doc['tree_model_identity']
        s['model']['nodes'][2]['parameters']['DelayTime']=typed(.003)
        s['sha256']=digest(s['model']);doc['identity']['tree_sha256']=s['sha256']
        with self.assertRaises(ValueError):self.audit(case,v,c)

    def test_fractional_peer_history_rejects_even_one_ulp_change(self):
        case=next(iter(CASES));v,c=fixture(case)
        t=v['interleaved-training.json']['cohort']['sessions'][1]['training']['peer_transitions'][0]
        t['latent_ticks'][0]=math.nextafter(t['latent_ticks'][0],math.inf)
        with self.assertRaises(ValueError):self.audit(case,v,c)

    def test_reference_barrier_or_private_peer_interleaving_reject(self):
        case=next(iter(CASES))
        for mode in ('barrier','private'):
            v,c=fixture(case);p=v['interleaved-training.json']['presentations']
            if mode=='barrier':p[0]['before_reference_barrier']=False
            else:p[7],p[9]=p[9],p[7]
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.audit(case,v,c)

    def test_edit_revision_or_fixed_last_delay_substitution_reject(self):
        case=list(CASES)[1]
        for mode in ('revision','last'):
            v,c=fixture(case);e=v['interleaved-training.json']['cohort']['sessions'][0]['training']['edit_journal'][0]
            if mode=='revision':e['resulting_revision']='f'*64
            else:e['after_ticks'][-1]=5
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.audit(case,v,c)

    def test_fresh_joint_events_or_physical_after_image_must_match(self):
        case=list(CASES)[1]
        for mode in ('events','image'):
            v,c=fixture(case);j=v['interleaved_joint0.json']
            if mode=='events':j['receivers'][0]['neuron_events']=[]
            else:j['tree_after']=tree({'r1':[99,4]})
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.audit(case,v,c)

    def test_native_journal_id_or_reported_activity_cannot_be_substituted(self):
        case=list(CASES)[1]
        for mode in ('id','counts'):
            v,c=fixture(case)
            if mode=='id':v['interleaved_window0.json']['evidence']['observation']['specification']['trial_id']='another'
            else:v['interleaved-training.json']['receiver_activity_events'][0]['origin_events']=999
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.audit(case,v,c)

    def test_pulse_extraction_checks_end_and_right_censoring(self):
        rows=[[0.],[1.],[1.],[0.],[2.]]
        self.assertEqual(pulses(rows,0),[dict(onset_tick=1,end_tick=3,peak=1.,right_censored=False),
                                        dict(onset_tick=4,end_tick=5,peak=2.,right_censored=True)])

    def test_joint_port_swap_is_not_hidden_by_boundary_name_projection(self):
        case=list(CASES)[1];v,c=fixture(case)
        paths=v['interleaved_joint0.json']['bindings']['receivers'][0]['paths']
        paths[0]['port'],paths[1]['port']=paths[1]['port'],paths[0]['port']
        with self.assertRaises(ValueError):self.audit(case,v,c)

    def test_projection_cannot_hide_a_changed_physical_binding_destination(self):
        case=list(CASES)[1];v,c=fixture(case);row=v['interleaved_joint0.json']['receivers'][0]
        changed=copy.deepcopy(row['model_before'])
        changed['model']['bindings'][0]['destination']='$.Soma1.ExcSynapse1.Input'
        changed['sha256']=digest(changed['model']);row['model_before']=changed;row['model_after']=copy.deepcopy(changed)
        with self.assertRaises(ValueError):self.audit(case,v,c)

    def test_declared_sample_budget_is_distinct_from_actual_window_count(self):
        case=list(CASES)[1];v,c=fixture(case)
        self.assertEqual(v['interleaved_joint0.json']['samples'],601)
        v['interleaved_joint0.json']['stimulus']['maximum_samples']=601
        with self.assertRaises(ValueError):self.audit(case,v,c)
