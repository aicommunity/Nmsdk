"""Synthetic numeric interleaving journals; no Native outcomes fabricated."""
import copy
import math
import unittest
from test_p8_interleaved_peer_reading import fixture as peer_fixture
from p8_scientific_parent_reading import digest,ordered_paths
from p8_interleaved_managed_journal import read_managed_interleaved_journal


def fixture(count=2):
    stream,report,tree=peer_fixture(count)
    stream.targets=[dict(receiver_id=rid,original_row=dict(isi_s=[.001,.004,.007,.013])) for rid in stream.ids]
    results={rid:{} for rid in stream.ids};position=4*count;counts={rid:4 for rid in stream.ids}
    for step in report['private_steps']:
        actor=step['receiver_id'];size=step['actual_actor_presentations']
        after=stream.global_captures[position+size]['tree_sha256'] if position+size<len(stream.global_captures) else tree
        descriptor=copy.deepcopy(stream.initial_descriptors[actor]);descriptor['tree_sha256']=after
        if size==2:results[actor][counts[actor]+1]=digest(descriptor)
        position+=size;counts[actor]+=size
    for rid,row in zip(stream.ids,report['cohort']['sessions']):
        captures=stream.captures[rid];paths=ordered_paths(stream.ids,rid);training=row['training'];journal=[]
        for k,c in enumerate(captures):
            c['delays']=[math.nextafter((20-c['epoch'])/20000,math.inf) if c['epoch'] else .001,.001,.001,.001]
            times=[.1]*4
            if c['purpose']=='MeasuringInput':times[c['input']]=.1002
            c['observation']=dict(stimuli=[dict(time=0.)],peaks=[dict(raw_potential=1.,time=t,plateau_end=t) for t in times])
            journal.append(dict(kind='presentation',run_id=c['trial'][0],trial_id=c['trial'][1],purpose=c['purpose'],
                input_index=c['input'],epoch=c['epoch'],model_revision=c['revision'],raw_potential=1.,
                arrival=times[c['input']],plateau_end=times[c['input']]))
            if c['purpose']=='MeasuringInput':
                journal.append(dict(kind='candidate_measurement',input_index=c['input'],epoch=c['epoch'],model_revision=c['revision'],
                    raw_potential=1.,target_raw_potential=1.,amplitude_residual=0.,timing_residual_low=.1002-.1,
                    timing_residual_high=.1002-.1,within_timing=False,within_amplitude=True,parameter_changed=True,
                    delay_ticks=20-c['epoch']-1,resulting_revision=results[rid][k]))
        protocol=dict(schema_version=3,routing='axone_full_burst',wave_assignment='ordered_whole_burst',peak_selection='assigned_burst_wave',
            pattern_hash=digest(stream.targets[stream.ids.index(rid)]['original_row']['isi_s']),
            inputs=[dict(id=p['id'],stimulus_id='pulse'+str(i)) for i,p in enumerate(paths)],
            stimulus_ids=['pulse'+str(i) for i in range(4)],origin_stimulus_id='pulse0')
        training.update(maximum_presentations=128,maximum_delay_ticks=12000,maximum_synapses=1,normalization='synapse_count',
            minimum_resistance=86e6,maximum_resistance=86e6,source_isi_s=[.001,.004,.007,.013],window_end_tick=30000,
            verification_protocol=protocol,classification_evaluated=False,portable_training_proof=False,journal=journal,training_complete=True)
        training['final_certificate'].update(exact=True,residuals=[dict(trial_id=captures[-4+i]['trial'][1],input_id=paths[i]['id'],
            target_raw_potential=1.,measured_raw_potential=1.,amplitude_residual=0.,amplitude_tolerance=.01,
            timing_low=0.,timing_high=0.,within_amplitude=True,within_timing=True) for i in range(4)])
    return stream,report,tree


class ManagedInterleavedJournalTests(unittest.TestCase):
    def test_numeric_residuals_and_peer_changes_all_rosters(self):
        for count in (1,2,4,8,16):
            stream,report,tree=fixture(count)
            for i,rid in enumerate(stream.ids):
                with self.subTest(receivers=count,receiver=rid):
                    result=read_managed_interleaved_journal(stream,report,rid,final_tree_sha256=tree)
                    self.assertTrue(result['exact']);self.assertEqual(result['delay_edits'],2 if i==count-1 else 1)
                    self.assertFalse(result['scientific_TrainCal_accepted']);self.assertFalse(result['private_receipt_content_read'])

    def reject(self,change):
        s,r,t=fixture();v=r['cohort']['sessions'][0]['training'];change(s,r,v)
        with self.assertRaises((ValueError,KeyError)):read_managed_interleaved_journal(s,r,'R0',final_tree_sha256=t)

    def test_global_next_capture_is_not_own_resulting_revision(self):
        def change(s,r,v):next(e for e in v['journal'] if e['kind']=='candidate_measurement')['resulting_revision']=s.captures['R0'][6]['revision']
        self.reject(change)

    def test_wrong_candidate_numeric_residuals(self):
        for key,value in (('raw_potential',2.),('amplitude_residual',.1),('timing_residual_low',0.),('within_timing',True)):
            self.reject(lambda s,r,v:next(e for e in v['journal'] if e['kind']=='candidate_measurement').update({key:value}))

    def test_proposed_delay_must_match_observed_bits(self):
        self.reject(lambda s,r,v:next(e for e in v['journal'] if e['kind']=='candidate_measurement').update(delay_ticks=17))

    def test_captured_measured_potential_is_independent(self):
        self.reject(lambda s,r,v:s.captures['R0'][5]['observation']['peaks'][0].update(raw_potential=2.))

    def test_certificate_numeric_residual_and_exact_flag(self):
        self.reject(lambda s,r,v:v['final_certificate']['residuals'][0].update(timing_high=.01))
        self.reject(lambda s,r,v:v['final_certificate'].update(exact=False))

    def test_no_peer_erasure_or_certificate_rebase(self):
        self.reject(lambda s,r,v:v.update(peer_transitions=[]))
        self.reject(lambda s,r,v:v['final_certificate'].update(model_revision=v['current_model_revision']))

    def test_journal_presentation_must_match_primary_trial(self):
        self.reject(lambda s,r,v:v['journal'][0].update(trial_id='invented'))


if __name__=='__main__':unittest.main()