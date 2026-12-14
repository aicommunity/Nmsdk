"""Read scientific private P8 sequential Train/fresh-joint/Cal/export.

One full primary window at a time; no simulator and no Test input. This first
reader refuses interleaved training until its independent journal semantics
are implemented. Caller separately attests closed execution,
runtime, permanent primary claim and sealed inventory. A valid negative Train
or Cal is an outcome, not a reason to require Exact or Confirmed.
"""
import copy
import math
from pathlib import Path
import re
import struct
from types import SimpleNamespace

from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from Scripts.StructTrain.TimeLearner.native_evidence import audit_axone_probe
from Scripts.StructTrain.TimeLearner.probe_diagnostics import read_partial_probe,audit_recorded_wave_diagnostics
from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import audit_window,identity
from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values,store_report
from Scripts.StructTrain.AxoneTimeLearner.joint_calibration_observation import close
from p8_scientific_artifact_reading import Study,postcal_export,strict_json
from p8_scientific_dense_reading import read_window,same_events
from p8_streaming_calibration_reading import CalibrationStream,requests,threshold


def need(condition,reason):
    if not condition:raise ValueError('p8_scientific_parent_'+reason)


def scalar(node,key):
    p=node['parameters'][key];d=p['data'];need(p['binding'] is False,'unbound_physical_scalar')
    need(d['type']=='binary64' and type(d['value']) is str and re.fullmatch('[0-9a-f]{16}',d['value']),'binary64_physical_scalar')
    return struct.unpack('>d',bytes.fromhex(d['value']))[0]


def ordered_paths(ids,rid):
    need(rid in ids,'known_actor')
    return [dict(id='axon_p'+str(i),port=('' if rid==ids[0] else rid+'_')+'p'+str(i),
        bank='Dendrite'+str(i)+'_1',soma='Soma'+str(i)) for i in range(1,5)]


def r2_arbor_identity(receiver,expected_hash):
    """Compare the Train descriptor to the arbor namespace, leaving native bytes intact."""
    identity(receiver,4)
    image=copy.deepcopy(receiver)
    ports=image['model']['stimulus_ports']
    bindings=[x for x in image['model']['bindings'] if x['kind']=='stimulus_port']
    need(len(ports)==len(bindings)==4,'r2_boundary_count')
    for i,(port,binding) in enumerate(zip(ports,bindings),1):
        train='axon_R02_p'+str(i)
        need(port==dict(id=train,type='matrix_binary64') and binding==dict(kind='stimulus_port',
             source=train,slot='0',target=f'$.Dendrite{i}_1.ExcSynapse1:Input'),'r2_ordered_bank_binding')
        port['id']=binding['source']='axon_p'+str(i)
    image['sha256']=digest(image['model'])
    need(identity(image,4)==expected_hash,'r2_same_receiver_under_declared_rename')
    return image


class TreeHistory:
    """Permit only owned first-three private Delay1 values between windows."""
    def __init__(self,condition):
        binding=condition['training_binding'];self.ids=[r['receiver_id'] for r in binding['receiver_targets']]
        self.initial=binding['physical_and_algorithm_parameters']['initial_delay_ticks'];self.masked=None;self.previous=None
        self.previous_actor=None;self.sha=None;self.latest=None
        self.owned={rid:['$.'+('' if rid==self.ids[0] else rid+'_')+'Leaf'+str(i)+'.Delay1' for i in range(1,5)] for rid in self.ids}

    def observe(self,image,actor=None,*,frozen=False):
        sha=identity(image);model=copy.deepcopy(image['model']);nodes={n['path']:n for n in model['nodes']};current={}
        for rid,paths in self.owned.items():
            for i,path in enumerate(paths):
                need(path in nodes,'every_private_leaf_exists');node=nodes[path];value=scalar(node,'DelayTime')
                ticks=value*20000;need(1<=round(ticks)<=12000 and close(ticks,round(ticks)),'delay_domain')
                if i==3:need(value==self.initial[3]/20000,'fixed_reference_delay')
                else:
                    current[path]=value
                    # Preserve all typed/property metadata: only data.value may change.
                    node['parameters']['DelayTime']['data']['value']='<owned-private-delay-value>'
        if self.masked is None:
            need(actor==self.ids[0] and not frozen,'first_training_actor')
            self.masked=model
            for rid,paths in self.owned.items():
                need(all(current[p]==self.initial[i]/20000 for i,p in enumerate(paths[:3])),'all_initial_private_delays')
        need(model==self.masked,'all_unowned_tree_physics_topology_and_metadata_unchanged')
        if self.previous is not None:
            allowed=set() if frozen else set(self.owned[self.previous_actor][:3])
            need(all(v==self.previous[p] or p in allowed for p,v in current.items()),'no_foreign_private_or_shared_edit')
        self.previous=current;self.previous_actor=actor if actor is not None else self.previous_actor
        self.sha=sha;self.latest=image
        return [current[p] for p in self.owned[actor][:3]]+[self.initial[3]/20000] if actor is not None else None


def relative(capture,index):
    o=capture['observation'];p=o['peaks'][index];origin=o['stimuli'][0]['time']
    return p['raw_potential'],p['time']-origin,p['plateau_end']-origin


def journal_reading(report,captures,paths,target):
    n=len(captures);protocol=report['verification_protocol'];isi=target['original_row']['isi_s']
    need(report['kind']=='axone_managed_training_attempt' and report['schema_version']==1 and
        report['maximum_presentations']==128 and report['maximum_delay_ticks']==12000 and report['maximum_synapses']==1 and
        report['normalization']=='synapse_count' and report['minimum_resistance']==report['maximum_resistance']==86e6 and
        report['source_isi_s']==isi and report['window_end_tick']==30000 and
        report['requested_presentations']==report['actual_presentations']==n and 1<=n<=128,'exact_managed_domain_and_counts')
    need(protocol['schema_version']==3 and protocol['routing']=='axone_full_burst' and protocol['wave_assignment']=='ordered_whole_burst' and
        protocol['peak_selection']=='assigned_burst_wave' and protocol['pattern_hash']==digest(isi) and
        protocol['inputs']==[dict(id=p['id'],stimulus_id='pulse'+str(i)) for i,p in enumerate(paths)] and
        protocol['stimulus_ids']==['pulse'+str(i) for i in range(4)] and protocol['origin_stimulus_id']=='pulse0','full_packet_protocol')
    need(report['classification_evaluated'] is report['portable_training_proof'] is False and report['peer_transitions']==[],
        'managed_sequential_scope')
    presentations=[e for e in report['journal'] if e['kind']=='presentation'];valid=sum(c['valid'] for c in captures)
    need(valid==report['completed_observations']==len(presentations),'completed_observations_from_data')
    seen=set()
    for k,c in enumerate(captures):
        trial=c['trial'];need(trial not in seen,'unique_actual_train_trial');seen.add(trial)
        if c['valid']:
            need(k<len(presentations),'journal_entry_for_valid_probe');e=presentations[k];v=relative(c,c['input'])
            need((e['run_id'],e['trial_id'])==trial and e['purpose']==c['purpose'] and e['input_index']==c['input'] and
                e['epoch']==c['epoch'] and e['model_revision']==c['revision'] and e['raw_potential']==v[0] and
                close(e['arrival'],v[1]) and close(e['plateau_end'],v[2]),'journal_measured_from_primary_trace')
        else:need(k==n-1 and report['state']=='InvalidObservation' and not report['training_complete'],'terminal_negative_probe')
    if valid>=4:
        need(all(c['purpose']=='CapturingReferences' and c['input']==i and c['epoch']==0 for i,c in enumerate(captures[:4])),
            'separate_initial_four_reference_trials')
    position=-1;transitions=set();edits=0
    for e in report['journal']:
        if e['kind']=='presentation':position+=1;continue
        need(e['kind']=='candidate_measurement' and valid>=4 and 1<=position<n-1 and position not in transitions,'located_candidate_measurement')
        transitions.add(position);a,b,anchor=captures[position],captures[position+1],captures[position-1];i=e['input_index']
        need(type(i) is int and 0<=i<3 and a['purpose']=='MeasuringInput' and a['input']==i and
            anchor['purpose']=='MeasuringAnchor' and anchor['input']==3 and
            a['revision']==anchor['revision']==e['model_revision'] and a['epoch']==anchor['epoch']==e['epoch'],'fresh_same_revision_anchor')
        measured,fixed,reference=relative(a,i),relative(anchor,3),relative(captures[i],i)
        low,high=measured[1]-fixed[2],measured[2]-fixed[1];amplitude=measured[0]-reference[0]
        timing=max(abs(low),abs(high))<=.0001;within_amplitude=abs(amplitude)<=.01*abs(reference[0])
        need(e['raw_potential']==measured[0] and e['target_raw_potential']==reference[0] and e['amplitude_residual']==amplitude and
            close(e['timing_residual_low'],low) and close(e['timing_residual_high'],high) and
            e['within_timing'] is timing and e['within_amplitude'] is within_amplitude,'independent_candidate_residuals')
        changed=e['parameter_changed'];need(type(changed) is bool,'typed_edit_decision')
        if changed:
            need(not timing and 'delay_ticks' in e and type(e['delay_ticks']) is int and 1<=e['delay_ticks']<=12000 and
                'synapses' not in e and 'resistance' not in e,'only_delay_training_edit')
            # Native delay storage may use nextafter so floor(seconds*Hz)
            # equals the proposed integer. Preserve the observed binary64;
            # do not demand a second representation produced by division.
            need(math.floor(b['delays'][i]*20000)==e['delay_ticks'] and
                all(b['delays'][k]==a['delays'][k] for k in range(4) if k!=i),'actual_integer_delay_transaction')
            edits+=1
        else:need(b['delays']==a['delays'],'no_edit_preserves_exact_delay_bits')
        need(b['epoch']==a['epoch']+int(changed) and b['revision']==e['resulting_revision'] and
            (b['revision']!=a['revision']) is changed,'actual_transaction_matches_journal')
    for k,(a,b) in enumerate(zip(captures,captures[1:])):
        if k not in transitions:need(a['delays']==b['delays'] and a['revision']==b['revision'] and a['epoch']==b['epoch'],'no_unjournalled_change')
    need(report['current_model_revision']==captures[-1]['revision'] and report['model_epoch']==captures[-1]['epoch'],'terminal_training_revision')
    if report['state']!='InvalidObservation':
        need(report['state'] in ('Exact','OutsideTolerance','BudgetExhausted') and valid==n and n>=8,'closed_managed_search')
        certificate=report.get('final_certificate');need(type(certificate) is dict,'fresh_final_certificate')
        finals=captures[-4:];need(all(c['purpose']=='FinalVerification' and c['input']==i for i,c in enumerate(finals)) and
            len({c['revision'] for c in finals})==len({c['trial'][0] for c in finals})==1 and
            certificate['model_revision']==report['current_model_revision'] and certificate['model_epoch']==report['model_epoch'] and
            certificate['reference_model_revision']==captures[0]['revision'] and certificate['reference_model_epoch']==0 and
            len(certificate['residuals'])==4,'fresh_complete_frozen_final_pass')
        fixed=relative(finals[-1],3);exact=True
        for i,r in enumerate(certificate['residuals']):
            measured,ref=relative(finals[i],i),relative(captures[i],i);low,high=measured[1]-fixed[2],measured[2]-fixed[1]
            amplitude=measured[0]-ref[0];tolerance=.01*abs(ref[0]);wa=abs(amplitude)<=tolerance;wt=max(abs(low),abs(high))<=.0001;exact=exact and wa and wt
            need(r['trial_id']==finals[i]['trial'][1] and r['input_id']==paths[i]['id'] and r['target_raw_potential']==ref[0] and
                r['measured_raw_potential']==measured[0] and r['amplitude_residual']==amplitude and r['amplitude_tolerance']==tolerance and
                close(r['timing_low'],low) and close(r['timing_high'],high) and r['within_amplitude'] is wa and r['within_timing'] is wt,
                'certificate_recomputed_from_primary_trace')
        need(certificate['exact'] is exact and report['training_complete'] is exact and (report['state']=='Exact') is exact,'exact_verdict_from_measured_residuals')
    return dict(complete=True,state=report['state'],exact=report['training_complete'],presentations=n,valid_observations=valid,delay_edits=edits,
        search_order_reimplemented=False,all_actual_transactions_and_terminal_residuals_checked=True)


def training_terminal_prefix(actual,recorded,source,*,packet_preserved,reasons):
    """Native Finish appends a channel before checking its packet assignment.

    On the first failed assignment it throws and serializes that prefix only.
    All channels remain present in dense primary data. Never invent absent
    native event lists, or mistake the prefix length for the physical roster.
    """
    need(type(actual) is list and len(actual)==4 and type(recorded) is list and
        1<=len(recorded)<=4 and type(source) is list and len(source)==4 and
        type(packet_preserved) is bool and type(reasons) is list,'training_terminal_prefix_shape')
    for own,saved in zip(actual,recorded):same_events(own,saved)
    valid=[len(events)==4 and not any(e['right_censored'] for e in events) and
        all(e['onset_tick']>=s['onset_tick'] for e,s in zip(events,source)) for events in actual]
    if packet_preserved:
        need(len(recorded)==4 and all(valid),'full_positive_training_terminal_roster')
    else:
        need('axone_probe_terminal_packet_loss_extra_or_censored' in reasons and
            all(valid[:len(recorded)-1]) and not valid[len(recorded)-1],
            'negative_prefix_ends_at_first_actual_failed_terminal')
    return dict(complete=True,physical_terminal_channels=4,serialized_native_terminal_channels=len(recorded),
        all_four_reconstructed_from_dense=True,unserialized_native_event_lists_invented=False,
        actual_terminal_packet_counts=[len(v) for v in actual],packet_preserved=packet_preserved)


class PhysicalTrainStream:
    method_names=frozenset()

    def __init__(self,condition,initial,output,*,capture_metadata_profile='current_P8_full_native_events_v1',
                 schedule_profile='current_complete_sessions_v1'):
        need(schedule_profile in ('current_complete_sessions_v1','current_interleaved_managed_v1'),
            'explicit_known_physical_schedule_profile')
        schedule='complete_sessions' if schedule_profile=='current_complete_sessions_v1' else 'safe_step_round_robin'
        need(condition['training_binding']['method'] in self.method_names and condition['schedule']==schedule and
            (schedule_profile=='current_complete_sessions_v1' or condition['training_binding']['method']=='managed'),
            'explicit_supported_method_and_schedule')
        self.schedule_profile=schedule_profile
        self.condition=condition;self.targets=condition['training_binding']['receiver_targets'];self.ids=[r['receiver_id'] for r in self.targets]
        need([r['receiver_id'] for r in initial['recipients']]==self.ids,'initial_roster')
        self.initial=initial;self.output=Path(output);self.tree=TreeHistory(condition);self.captures={rid:[] for rid in self.ids}
        self.first_receiver={};self.sequence=[];self.scalars=0;self.terminal_packets=[];self.source=None
        need(capture_metadata_profile in ('current_P8_full_native_events_v1','legacy_P5_dense_events_only_v1'),
            'explicit_physical_capture_metadata_profile')
        self.capture_profile=capture_metadata_profile
        self.r2_ports=condition.get('native_attempt_id') in (
            'p8-traincal679-n15-span25-r02-managed-roundrobin-01',
            'p8-traincal679-n15-span25-r02-managed-seq-01')
        self.original_receivers={}
        if self.r2_ports:
            need(self.ids==['R01','R02'] and condition['training_binding']['method']=='managed','r2_fixed_pair')

    def training_paths(self,rid):
        paths=ordered_paths(self.ids,rid)
        if self.r2_ports and rid=='R02':
            for p in paths:p['id']='axon_'+p['port']
        return paths

    def consume(self,root,value):
        rid=value['receiver_id'];need(rid in self.ids and value['capture_complete'] is True,'complete_training_capture')
        native_fields={'source_events','terminal_events','reasons'}
        if self.capture_profile=='current_P8_full_native_events_v1':
            need(native_fields<=set(value),'current_native_source_terminal_and_reason_tables_required')
        else:need(not native_fields.intersection(value) and value['packet_preserved'] is True,
            'explicit_legacy_capture_without_native_event_tables_only_for_preserved_packet')
        ordinal=len(self.sequence);paths=self.training_paths(rid);target=self.targets[self.ids.index(rid)]
        self.sequence.append(rid)
        if self.schedule_profile=='current_complete_sessions_v1':
            need(self.sequence==sorted(self.sequence,key=self.ids.index),'complete_receiver_session_order')
        delays=self.tree.observe(value['tree_model_identity'],rid)
        if ordinal==0:need(self.tree.sha==self.initial['tree_sha256'],'initial_tree_fingerprint')
        receiver=value['receiver_model_identity'];rs=identity(receiver,4);expected=self.initial['recipients'][self.ids.index(rid)]
        if self.r2_ports and rid=='R02':
            self.original_receivers.setdefault(rid,receiver)
            need(receiver==self.original_receivers[rid],'r2_original_image_constant')
            receiver=r2_arbor_identity(receiver,expected['model_sha256'])
        need(receiver['sha256']==expected['model_sha256'] and threshold(receiver)[0]==expected['threshold'],'fixed_receiving_bank_and_receiver_physics')
        if rid not in self.first_receiver:self.first_receiver[rid]=receiver
        need(receiver==self.first_receiver[rid],'same_full_static_receiver_image')
        combined=value['identity'];need(combined['tree_sha256']==self.tree.sha and combined['receiver_sha256']==rs and
            combined['frequency_hz']==20000 and combined['paths']==paths,'actual_model_revision_components')
        if self.source is None:self.source=combined['source']
        need(combined['source']==self.source and digest(self.source)==self.initial['source_model_sha256'],'ordinary_source_profile_unchanged')
        reference=value['traces'];projection=self.output/('train'+str(ordinal)+'-actor.csv')
        checked=read_window(root,reference,self.ids,target['original_row']['expected_source_ticks'],projection=projection,actor_id=rid)
        actor=checked['receivers'][self.ids.index(rid)]
        source=checked['source_events']
        if self.capture_profile=='current_P8_full_native_events_v1':
            same_events(source,value['source_events'])
            terminal_reading=training_terminal_prefix(actor['terminal_events'],value['terminal_events'],source,
                packet_preserved=value['packet_preserved'],reasons=value['reasons'])
        else:
            need(all(len(events)==4 and not any(e['right_censored'] for e in events) and
                all(e['onset_tick']>=s['onset_tick'] for e,s in zip(events,source)) for events in actor['terminal_events']),
                'legacy_packet_independently_reconstructed_from_every_dense_terminal')
            terminal_reading=dict(complete=True,physical_terminal_channels=4,all_four_reconstructed_from_dense=True,
                actual_terminal_packet_counts=[len(v) for v in actor['terminal_events']],packet_preserved=True,
                serialized_native_terminal_channels=None,native_event_tables_available=False,
                unserialized_native_event_lists_invented=False)
        preserved=value['packet_preserved']
        packet=value['evidence'];probe=audit_axone_probe(packet,projection);observation=packet['observation'];prepared=packet['prepared'];revision=digest(combined)
        need(prepared['base_model_revision']==prepared['effective_model_revision']==packet['current_base_revision']==revision and
            value['input_index'] in range(4) and prepared['input_id']==paths[value['input_index']]['id'] and
            observation['specification']['pattern_hash']==digest(target['original_row']['isi_s']) and
            value['integration_admission']['valid'] is True,'bound_probe_and_integration_context')
        need(observation['specification']['stimulus_profile']==dict(generator_class='NPulseGeneratorTransit',amplitude=1.,pulse_length=.001,
            frequency_hz=20000.,frequency_deviation=0.,use_transit_signal=False,use_pattern_output=False),'ordinary_full_packet_source_profile')
        diagnostics=None
        if not probe['valid_observation']:
            o,spec,freq,samples,channels,quality=read_partial_probe(packet,projection)
            need(quality['recorded_window_complete'] is True and channels==4 and freq==20000 and len(samples)==30001,'complete_negative_training_trace')
            diagnostics=audit_recorded_wave_diagnostics(o,spec,samples,quality)
        self.captures[rid].append(dict(observation=observation,revision=revision,epoch=prepared['model_epoch'],purpose=value['purpose'],
            input=value['input_index'],trial=(observation['specification']['run_id'],observation['specification']['trial_id']),
            valid=probe['valid_observation'],delays=delays,packet_preserved=preserved,diagnostics=diagnostics,
            terminal_reading=terminal_reading))
        self.scalars+=checked['scalars'];self.terminal_packets.append([len(e) for e in actor['terminal_events']])
        return checked

class ManagedTrainStream(PhysicalTrainStream):
    method_names=frozenset({'managed'})

    def finish(self,report):
        need(report['kind']=='axone_arbor_managed_sequential_training' and report['schema_version']==1 and report['phase']=='Complete' and
            report['sessions_complete'] is True and report['recovery_required'] is False and report['reason']==report['stop_reason']=='' and
            report['completed_receivers']==report['receiver_count']==len(self.ids) and report['interleaved'] is report['shared_plasticity'] is
            report['old_certificates_transferred'] is report['classification_evaluated'] is False and
            [r['receiver_id'] for r in report['receivers']]==self.ids,'closed_sequential_coordinator')
        results=[]
        for rid,target,row in zip(self.ids,self.targets,report['receivers']):
            captures=self.captures[rid];need(captures and len(row['presentations'])==len(captures),'all_receiver_presentations')
            for c,p in zip(captures,row['presentations']):
                need(p==dict(trial_id=c['trial'][1],purpose=c['purpose'],capture_complete=True,packet_preserved=c['packet_preserved'],
                    observation_valid=c['valid']),'coordinator_journal_matches_every_actual_probe')
            result=journal_reading(row['training_at_closed_session'],captures,self.training_paths(rid),target)
            results.append(dict(receiver_id=rid,**result))
        return dict(complete=True,windows=len(self.sequence),dense_scalars=self.scalars,receiver_outcomes=results,
            terminal_packet_counts=self.terminal_packets,normalization_changes_allowed=False,independent_Test_performed=False)


def fresh_joint(study,training):
    outputs=[];bindings=None
    for ordinal,target in enumerate(training.targets):
        value=study.json('joint'+str(ordinal)+'.json');need(value['capture_complete'] is True and value['samples']==30001 and
            value['reasons']==[] and [r['receiver_id'] for r in value['receivers']]==training.ids,'complete_all_recipient_fresh_joint')
        # A final edit after the last training window is possible only for its
        # owner; report/journal reading already forbids an unobserved final edit.
        need(value['tree_before']==training.tree.latest and value['tree_after']==value['tree_before'],'fresh_joint_same_final_tree')
        if bindings is None:bindings=value['bindings']
        if getattr(training,'r2_ports',False):
            second=bindings['receivers'][1]
            need(second['id']=='R02' and second['receiver']=='Receiver_R02' and second['paths']==[
                dict(id='axon_p'+str(i),port='R02_p'+str(i),membrane='Dendrite'+str(i)+'_1',
                     soma='Soma'+str(i),source_endpoint='section_output') for i in range(1,5)],'r2_joint_binding')
        need(value['bindings']==bindings and digest(bindings)==training.initial['bindings_sha256'],'whole_original_bindings')
        checked=read_window(study.root,value['traces'],training.ids,target['original_row']['expected_source_ticks'])
        same_events(checked['source_events'],value['source_events'])
        for rid,row,data in zip(training.ids,value['receivers'],checked['receivers']):
            need(row['model_before']==row['model_after']==training.first_receiver[rid],'fresh_joint_static_receiver_image')
            need(len(row['terminal_events'])==4,'all_fresh_joint_terminals')
            for own,saved in zip(data['terminal_events'],row['terminal_events']):same_events(own,saved)
            same_events(data['neuron_events'],row['neuron_events'])
        study.accept_frame(value['traces']['dense']);outputs.append(dict(ordinal=ordinal,scalars=checked['scalars'],all_recipients_read=True))
    return dict(complete=True,windows=len(outputs),readings=outputs),bindings


def archive_graph(study,training,cal,bindings,*,archive_name='frozen-archive.json',source_trial=None):
    from Scripts.StructTrain.TimeLearner.composite_source_evidence import audit_snapshot,audit_identity,_classes,audit_dataset_source
    from Scripts.StructTrain.TimeLearner.capacitance_evidence import _images
    archive=study.json(archive_name);nodes=audit_snapshot(archive['graph']);definitions=_images(archive['class_definitions'])
    need(archive['bindings']==bindings and archive['image_definitions_sha256']==digest(definitions) and
        _classes(nodes)<=set(definitions),'archive_full_image_closure_and_bindings')
    declared=set()
    for definition in archive['class_definitions']:
        need(definition['name'] not in declared and set(definition['dependencies'])<=declared and
            definition['snapshot']['component_class']==(definition['name'] if definition['kind']=='native_required' else definition['base_class']),
            'archive_image_dependency_order')
        declared.add(definition['name'])
    expected_order=[bindings['dataset'],bindings['tree'],*[r['receiver'] for r in bindings['receivers']]]
    need(nodes['$']['class']=='NModel' and nodes['$']['frequency_hz']=='20000' and
        nodes['$']['child_order']==expected_order,'passive_archive_without_training_helpers')
    for name,image in [(bindings['tree'],training.tree.latest),*[(r['receiver'],cal.final_images[r['id']]) for r in bindings['receivers']]]:
        prefix='$.'+name;local=audit_identity(image);wanted={prefix+p[1:] for p in local}
        need({p for p in nodes if p==prefix or p.startswith(prefix+'.')}==wanted,'archive_subtree_inventory')
        for path,node in local.items():
            projected=copy.deepcopy(nodes[prefix+path[1:]]);projected['path']=path
            need(projected==node,'archive_subtree_equals_last_actual_physical_image')
    dataset={};prefix='$.'+bindings['dataset']
    for path,node in nodes.items():
        if path==prefix or path.startswith(prefix+'.'):
            local=copy.deepcopy(node);local['path']='$'+path[len(prefix):];dataset[local['path']]=local
    last=cal.source['trials'][(cal.total-1)%cal.n] if source_trial is None else source_trial
    audit_dataset_source(dataset,dict(dataset_class='NDatasetMatrix'),dict(generator_class='NPulseGeneratorTransit',amplitude=1.,pulse_length=.001,
        frequency_hz=20000,frequency_deviation=0.,use_transit_signal=False,use_pattern_output=False),last['isi_s'])
    return dict(complete=True,full_typed_graph_nodes=len(nodes),class_images=len(definitions),all_final_physical_nodes_match=True,
        source_matches_declared_packet=True,source_is_last_declared_Cal_packet=source_trial is None,native_XML_roundtrip_attested=False)


def read_parent(root,condition,output,*,original_store_root=None):
    need(original_store_root is None or type(original_store_root) is str,'explicit_original_store_root_string')
    output=Path(output);need(output.is_dir(),'existing_own_output')
    study=Study(root);export=postcal_export(study,condition);initial=study.json('initial-fingerprints.json')
    training_report=study.json('training-report.json')
    if condition['training_binding']['method']=='managed':train=ManagedTrainStream(condition,initial,output)
    else:
        from p8_local_train_reading import LocalTrainStream
        train=LocalTrainStream(condition,initial,output,{r['receiver_id']:r['training_at_closed_session'] for r in training_report['receivers']})
    references=study.json('training-windows.json')['windows']
    need(type(references) is list and 1<=len(references)<=128*len(train.ids) and len(references)==study.summary['training_windows'],
        'all_training_window_inventory')
    for ordinal,reference in enumerate(references):
        expected=study.named('train'+str(ordinal)+'.json');need(reference==expected,'ordered_exact_training_artifacts')
        value=study.json('train'+str(ordinal)+'.json');train.consume(study.root,value);study.accept_frame(value['traces']['dense'])
        if condition['training_binding']['method']=='managed':need(set(value['traces'])=={'samples','dense'},'managed_has_no_feedback_stream')
        else:study.accept_frame(value['traces']['feedback'])
    train_result=train.finish(training_report);joint_result,bindings=fresh_joint(study,train)
    return read_calibrated_export(study,condition,train,train_result,joint_result,bindings,initial,export,
        training_windows=len(references),original_store_root=original_store_root)


def read_calibrated_export(study,condition,train,train_result,joint_result,bindings,initial,export,*,
                           training_windows,original_store_root=None):
    """Common complete Cal/store/export checks after independently read Train/joint."""
    need(original_store_root is None or type(original_store_root) is str,'explicit_original_store_root_string')
    need(type(training_windows) is int and training_windows==len(train.sequence)==study.summary['training_windows'] and
        1<=training_windows<=128*len(train.ids) and train_result['complete'] is joint_result['complete'] is True and
        export['artifact_export_integrity_complete'] is True,'complete_prior_phases_and_exact_training_count')
    cal_source=condition['calibration_declaration'];cal=CalibrationStream(cal_source,study.json('calibration-report.json'))
    store=study.root.parent/'P8ScientificCalStore';expected={};dense_scalars=0
    for ordinal in range(cal.total):
        entry=study.json('cal-window'+str(ordinal)+'.json');phase=('Characterization','Candidate','Confirmation')[ordinal//cal.n]
        reference=entry['window_reference'];need(entry['ordinal']==ordinal and entry['phase']==phase and entry['capture_complete'] is True and
            reference not in expected,'actual_Cal_window_record');expected[reference]=(phase,ordinal)
        q=requests(cal_source,phase,ordinal);storage=audit_window(store,reference,requests=q,phase=phase,ordinal=ordinal)
        need(storage['calibration_loadable'] is True,'complete_native_Cal_frames_and_physical_binding')
        packet=values(store,reference);need(packet[0]['tree_before']==train.tree.latest and packet[0]['bindings']==bindings,'Cal_uses_final_trained_tree_and_all_bindings')
        cal.consume(reference,packet)
        checked=read_window(study.root,entry['traces'],train.ids,q[0]['source_ticks'],native_frames=[v['native']['samples'] for v in packet[1:]])
        for row,data in zip(packet[1:],checked['receivers']):
            physical=row['physical'];need(len(physical['terminal_events'])==4,'all_saved_Cal_terminal_paths')
            for own,saved in zip(data['terminal_events'],physical['terminal_events']):same_events(own,saved)
            same_events(data['neuron_events'],physical['neuron_events'])
        same_events(checked['source_events'],packet[0]['source_events'])
        dense_scalars+=checked['scalars'];study.accept_frame(entry['traces']['dense'])
        del packet,checked
    cal_result=cal.finish();original_store_report=study.json('calibration-store.json')
    if original_store_root is None:store_result=store_report(store,original_store_report,expected)
    else:
        from p8_peer_store_relocation import audit_relocated_store
        store_result=audit_relocated_store(store,original_store_report,expected,original_root=original_store_root)
    for rid in train.ids:need(cal.initial[rid]==train.first_receiver[rid],'Cal_starts_with_exact_trained_receiver')
    manifest=study.json('export-manifest.json');fp=manifest['fingerprints']
    need(fp['tree_sha256']==cal.tree_sha==train.tree.sha and fp['source_model_sha256']==initial['source_model_sha256'] and
        fp['bindings_sha256']==initial['bindings_sha256']==digest(bindings),'final_physical_fingerprints_joined')
    need(fp['recipients']==[dict(receiver_id=rid,**cal.latest[rid]) for rid in train.ids],'export_equals_last_actual_Cal_images')
    graph_result=archive_graph(study,train,cal,bindings);byte_result=study.remaining_bytes()
    streams_per_train=1 if condition['training_binding']['method']=='managed' else 2
    need(streams_per_train*training_windows+len(train.ids)+cal.total==sum(1 for r in study.records.values() if r['encoding']=='qt-qcompress-frames-v1'),
        'no_unread_or_extra_physical_windows')
    return dict(complete=True,case_id=condition['id'],training=train_result,fresh_joint=joint_result,calibration=cal_result,
        Cal_dense_scalars=dense_scalars,store=store_result,artifact_bytes=byte_result,export=export,archive_graph=graph_result,
        whole_TrainCal_data_semantics_read=True,closed_native_provenance_attested_by_reader=False,
        native_cold_import_performed=False,independent_Test_performed=False,full_P8_accepted=False,models_executed=False)


def read_retained_training(root,condition,output):
    """Explicitly read495's closed negative transition, never promote whole Cal.

    Validated typed final rest physics can be reconstructed in a fresh owner.
    This is no dynamic checkpoint, no native XML archive and no authority to
    train again. Native must compare every reconstructed image before any Cal.
    """
    study=Study(root);need(study.summary['kind']=='axone_p8_private_training_calibration_run' and
        study.summary['schema_version']==1 and study.summary['complete'] is False and
        study.summary['error']=='invalid_axone_arbor_source: explicit quiescent Reset required' and
        study.summary['scientific_P8_complete'] is study.summary['independent_Test_executed'] is False,
        'specific_closed_Train_to_Cal_transition_negative')
    need(study.json('case.json')==condition,'exact_original_case')
    report=study.json('training-report.json');need(study.summary['training_report']==report,'original_closed_training_report')
    initial=study.json('initial-fingerprints.json');train=ManagedTrainStream(condition,initial,output)
    references=study.json('training-windows.json')['windows'];need(type(references) is list and
        1<=len(references)<=128*len(train.ids),'bounded_retained_training_inventory')
    expected={'case.json','initial-fingerprints.json.zlib','training-report.json.zlib','training-windows.json.zlib'}
    for ordinal,reference in enumerate(references):
        name='train'+str(ordinal)+'.json';need(reference==study.named(name),'ordered_retained_window')
        value=study.json(name);train.consume(study.root,value);study.accept_frame(value['traces']['dense'])
        need(set(value['traces'])=={'samples','dense'},'managed_has_no_feedback_stream')
        expected.update((reference['path'],value['traces']['dense']['path']))
    trained=train.finish(report);joint,bindings=fresh_joint(study,train)
    for ordinal in range(len(train.ids)):
        row=study.json('joint'+str(ordinal)+'.json');expected.update((study.named('joint'+str(ordinal)+'.json')['path'],row['traces']['dense']['path']))
    need(set(study.records)==expected,'only_complete_Train_and_fresh_joint_artifacts')
    byte_result=study.remaining_bytes();fingerprints=dict(initial);fingerprints['tree_sha256']=train.tree.sha
    reconstruction=dict(kind='axone_p8_retained_training_rest_physics_source',schema_version=1,
        original_case_id=condition['id'],bindings=bindings,fingerprints=fingerprints,final_tree_identity=train.tree.latest,
        receivers=[dict(receiver_id=rid,model=train.first_receiver[rid]) for rid in train.ids],
        source_profile=train.source,training_outcomes=trained['receiver_outcomes'],
        dynamic_checkpoint=False,portable_training_certificate=False,actual_native_archive=False,
        Train_reexecution_allowed=False,independent_Test_available=False,
        requires_fresh_empty_owner=True,requires_exact_all_physical_images_before_Cal=True,
        Cal_continuation_execution_admitted=False,full_P8_accepted=False)
    return dict(complete=True,case_id=condition['id'],training=trained,fresh_joint=joint,artifact_bytes=byte_result,
        original_TrainCal_attempt_complete=False,original_failure_preserved=study.summary['error'],
        Cal_performed=False,export_performed=False,independent_Test_performed=False,
        closed_native_provenance_attested_by_reader=False,full_P8_accepted=False,models_executed=False),reconstruction


def read_continued_cal(root,condition,rest,original_report):
    """Join actual continued Cal to already verified499 rest physics.

    Caller must independently bind original495/499, current closed Native,
    first claim and audited zeroCal continuation, resource grant and full seal.
    This function reads every new physical image and scalar, without Train.
    """
    study=Study(root);export=postcal_export(study,condition,retained_Cal=True)
    need(rest['kind']=='axone_p8_retained_training_rest_physics_source' and rest['schema_version']==1 and
        rest['original_case_id']==condition['id'] and rest['dynamic_checkpoint'] is rest['actual_native_archive'] is
        rest['Train_reexecution_allowed'] is rest['Cal_continuation_execution_admitted'] is False,'original_verified_rest_source')
    ids=[r['receiver_id'] for r in condition['training_binding']['receiver_targets']];fp=rest['fingerprints'];bindings=rest['bindings']
    need([r['receiver_id'] for r in rest['receivers']]==ids==[r['receiver_id'] for r in fp['recipients']] and
        study.json('initial-fingerprints.json')==fp and study.json('training-report.json')==original_report,'exact_original_report_and_trained_roster')
    recon=study.json('reconstruction.json');witness=study.json('restored-physics.json');grant=recon['admission']
    need(recon==study.summary['reconstruction'] and recon['kind']=='axone_p8_actual_retained_Train_reconstruction' and
        recon['schema_version']==1 and recon['case_id']==condition['id'] and recon['fingerprints']==fp and
        recon['physical_calculations_before_Cal']==0 and recon['Train_reexecuted'] is recon['dynamic_checkpoint'] is False and
        recon['full_tree_image_matches'] is recon['all_full_receiver_images_match'] is recon['bindings_match'] is True and
        recon['restored_physics']==study.named('restored-physics.json'),'actual_reconstruction_report')
    need(grant['kind']=='axone_p8_Cal_continuation_runtime_admission' and grant['schema_version']==1 and
        grant['original_case_id']==condition['id'] and grant['original_case_record']==rest['original_case_record'] and
        grant['independent_training_reading']==rest['independent_training_reading'] and grant['original_sealed_pointer']==rest['original_sealed_pointer'] and
        grant['rest_physics_source']==recon['source'] and grant['training_report_sha256']==digest(original_report) and
        grant['Train_reexecution_allowed'] is grant['independent_Test_allowed'] is False and grant['Cal_execution_allowed'] is True,
        'actual_Cal_grant_binds_original_Train_without_reexecution')
    need(witness['kind']=='axone_p8_actual_retained_Train_physics' and witness['schema_version']==1 and
        witness['physical_calculations']==0 and witness['Train_reexecuted'] is False and witness['fingerprints']==fp and
        witness['bindings']==bindings and witness['tree']==rest['final_tree_identity'] and witness['receivers']==rest['receivers'],
        'all_actual_restored_physical_images_equal_verified_Train')
    identity(witness['tree']);identity(witness['source']);source=copy.deepcopy(witness['source']['model'])
    need(len(source['nodes'])==1,'one_actual_ordinary_generator');parameters=source['nodes'][0]['parameters']
    need('Frequency' in parameters and 'Delay' in parameters,'native_one_shot_controls_present');parameters.pop('Frequency');parameters.pop('Delay')
    need(source==rest['source_profile'] and digest(source)==fp['source_model_sha256'] and digest(bindings)==fp['bindings_sha256'],
        'full_actual_source_guard_and_bindings')
    models={r['receiver_id']:r['model'] for r in rest['receivers']}
    for rid,row in zip(ids,fp['recipients']):
        need(identity(models[rid],4)==row['model_sha256'] and threshold(models[rid])[0]==row['threshold'],'every_restored_receiver')
    before=study.json('pre-Cal-archive.json');unsigned=dict(before);unsigned.pop('sha256')
    need(before['kind']=='axone_arbor_network_archive' and before['schema_version']==1 and
        before['dynamic_checkpoint'] is before['training_attested'] is before['classifier_attested'] is False and
        before['lineage_role']=='external_reference_only' and before['lineage']==dict(run_id=condition['id']) and
        before['sha256']==recon['pre_Cal_archive_sha256']==digest(unsigned) and recon['pre_Cal_archive']==study.named('pre-Cal-archive.json'),
        'actual_pre_Cal_archive_and_only_allowed_lineage')
    train=SimpleNamespace(tree=SimpleNamespace(latest=rest['final_tree_identity']))
    initial_cal=SimpleNamespace(final_images=models)
    pre_graph=archive_graph(study,train,initial_cal,bindings,archive_name='pre-Cal-archive.json',
        source_trial=condition['training_binding']['receiver_targets'][0]['original_row'])
    cal_source=condition['calibration_declaration'];cal=CalibrationStream(cal_source,study.json('calibration-report.json'))
    need([r['receiver_id'] for r in cal_source['recipients']]==ids,'same_Cal_recipients')
    store=Path(root).parent/'P8ScientificCalStore';expected={};scalars=0;events=[]
    for ordinal in range(cal.total):
        entry=study.json('cal-window'+str(ordinal)+'.json');phase=('Characterization','Candidate','Confirmation')[ordinal//cal.n]
        reference=entry['window_reference'];need(entry['ordinal']==ordinal and entry['phase']==phase and
            entry['capture_complete'] is True and reference not in expected and set(entry['traces'])=={'samples','dense'},'complete_continued_Cal_window')
        expected[reference]=(phase,ordinal);q=requests(cal_source,phase,ordinal)
        storage=audit_window(store,reference,requests=q,phase=phase,ordinal=ordinal)
        need(storage['calibration_loadable'] is True,'all_native_frames_and_actual_physical_images')
        packet=values(store,reference);need(packet[0]['tree_before']==rest['final_tree_identity'] and
            packet[0]['bindings']==bindings,'Cal_uses_exact_restored_tree_and_all_bindings')
        cal.consume(reference,packet)
        checked=read_window(study.root,entry['traces'],ids,q[0]['source_ticks'],native_frames=[v['native']['samples'] for v in packet[1:]])
        same_events(checked['source_events'],packet[0]['source_events']);counts=[]
        for row,data in zip(packet[1:],checked['receivers']):
            physical=row['physical'];need(len(physical['terminal_events'])==4,'all_actual_Cal_terminal_paths')
            for own,saved in zip(data['terminal_events'],physical['terminal_events']):same_events(own,saved)
            same_events(data['neuron_events'],physical['neuron_events']);counts.append([len(e) for e in data['terminal_events']])
        events.append(dict(ordinal=ordinal,terminal_packet_counts=counts));scalars+=checked['scalars'];study.accept_frame(entry['traces']['dense'])
        del packet,checked
    result=cal.finish();store_result=store_report(store,study.json('calibration-store.json'),expected)
    need(cal.initial==models and cal.tree_sha==fp['tree_sha256'],'Cal_starts_from_verified_Train_and_freezes_tree')
    final=study.json('export-manifest.json')['fingerprints']
    need(final['tree_sha256']==fp['tree_sha256'] and final['source_model_sha256']==fp['source_model_sha256'] and
        final['bindings_sha256']==fp['bindings_sha256'] and final['recipients']==[dict(receiver_id=rid,**cal.latest[rid]) for rid in ids],
        'actual_post_Cal_export_equals_last_measured_images')
    final_graph=archive_graph(study,train,cal,bindings);bytes_result=study.remaining_bytes()
    wanted={'case.json','initial-fingerprints.json.zlib','training-report.json.zlib','restored-physics.json.zlib',
        'pre-Cal-archive.json.zlib','reconstruction.json.zlib','calibration-report.json.zlib','calibration-store.json.zlib',
        'frozen-archive.json.zlib','frozen-calibration-report.json.zlib','export-manifest.json','evaluation-freeze.json'}
    for ordinal in range(cal.total):wanted.update(('cal-window'+str(ordinal)+'.json.zlib','cal'+str(ordinal)+'.csv.qcf'))
    need(set(study.records)==wanted,'exact_continuation_artifacts_no_new_Train_or_undeclared_windows')
    return dict(complete=True,case_id=condition['id'],original_Train_primary_reading_reused=True,Train_reexecuted=False,
        actual_restored_physics_independently_checked=True,pre_Cal_archive=pre_graph,calibration=result,Cal_dense_scalars=scalars,
        terminal_packet_events=events,store=store_result,export=export,final_archive_graph=final_graph,artifact_bytes=bytes_result,
        native_XML_roundtrip_attested=False,closed_native_claim_and_resource_provenance_attested_by_reader=False,
        independent_Test_performed=False,models_executed=False,full_P8_accepted=False)
