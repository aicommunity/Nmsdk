"""Synthetic journal tests only; no fabricated scientific/native acceptance."""
import copy
import math
import unittest
from p8_interleaved_schedule_reading import audit_managed_schedule


def fixture(count=2):
    ids=['R'+str(i) for i in range(count)]
    targets=[dict(receiver_id=rid,original_row=dict(isi_s=[.001+i*.0001,.004,.007,.013])) for i,rid in enumerate(ids)]
    windows=[]
    def add(rid,purpose,index):
        windows.append(dict(receiver_id=rid,purpose=purpose,input_index=index,capture_complete=True,packet_preserved=True,
            evidence=dict(observation=dict(valid=True,specification=dict(run_id='analytic_'+rid,trial_id='w'+str(len(windows)))))))
    for i in range(4):
        for rid in ids:add(rid,'CapturingReferences',i)
    steps=[]
    for group in range(2):
        for rid in ids:
            if group==0:add(rid,'MeasuringAnchor',3);add(rid,'MeasuringInput',0)
            else:
                for i in range(4):add(rid,'FinalVerification',i)
            steps.append(dict(kind='axone_validated_private_peer_step',schema_version=1,step_serial=str(len(steps)+1),
                receiver_id=rid,actual_actor_presentations=2 if group==0 else 4,peer_transitions_applied=count-1,
                whole_retained_context_verified=True,tree_changed=False,receiving_bank_changed=False,references_recaptured=False,
                peer_algorithms_restarted=False,fractional_delays_reinitialized=False,source_packet_split=False,
                shared_edit_authorized=False,native_execution_attested=False))
    presentations=[]
    for ordinal,v in enumerate(windows):
        spec=v['evidence']['observation']['specification']
        presentations.append(dict(receiver_id=v['receiver_id'],purpose=v['purpose'],**spec,capture_complete=True,
            packet_preserved=True,observation_valid=True,before_reference_barrier=ordinal<4*count))
    packets=[];previous=targets[0]['original_row']['isi_s'];by_id={t['receiver_id']:t['original_row']['isi_s'] for t in targets}
    selection=ids+[v['receiver_id'] for v in windows[:4*count]]+[v['receiver_id'] for v in steps]+ids
    for ordinal,rid in enumerate(selection):
        isi=by_id[rid];changed=isi!=previous
        packets.append(dict(receiver_id=rid,source_isi_s=list(isi),selection_boundary='SessionInitialization' if ordinal<count else 'ClosedPresentation',
            matrix_changed=changed,source_rebuilt=changed,source_ready=True,only_declared_matrix_data_changed=True,physical_steps=0,
            before_model_sha256='1'*64,after_model_sha256=('2' if changed else '1')*64))
        previous=isi
    report=dict(kind='axone_arbor_interleaved_training',schema_version=1,phase='Complete',stage='FreshJointReadout',reason='',
        receiver_training_count=count,all_physical_receivers=count,initialized_sessions=count,
        original_reference_barrier_complete=True,training_helpers_removed=True,training_complete=True,
        fresh_joint_pattern_readouts_complete=True,independent_Cal_Test_required=True,recovery_required=False,
        sessions_restarted=False,references_recaptured=False,source_packet_split=False,shared_plasticity=False,
        classifier_accepted=False,full_P8_accepted=False,physical_steps_performed_by_coordinator=0,
        presentations=presentations,private_steps=steps,closed_training_cohort=dict(verified_private_steps=steps),
        cohort=dict(verified_private_steps=steps),source_packet_selections=packets,
        joint_readouts=[dict(packet_receiver_id=rid,samples=30001,observed_receivers=count,capture_complete=True,classifier_accepted=False) for rid in ids])
    return report,windows,targets


class InterleavedScheduleTests(unittest.TestCase):
    def test_rosters_and_no_scientific_acceptance_claim(self):
        for n in (1,2,4,8,16):
            with self.subTest(receivers=n):
                r,w,t=fixture(n);result=audit_managed_schedule(r,w,t)
                self.assertEqual(result['primary_training_windows'],10*n)
                self.assertFalse(result['scientific_TrainCal_accepted'])
                self.assertFalse(result['dense_samples_read'])
                self.assertFalse(result['peer_revision_semantics_read'])

    def reject(self,change):
        r,w,t=fixture();change(r,w,t)
        with self.assertRaises((ValueError,KeyError)):audit_managed_schedule(r,w,t)

    def test_foreign_actor_inside_private_pair(self):
        def change(r,w,t):w[9]['receiver_id']='R1';r['presentations'][9]['receiver_id']='R1'
        self.reject(change)

    def test_reference_order_even_when_journal_matches(self):
        def change(r,w,t):w[0],w[1]=w[1],w[0];r['presentations'][0],r['presentations'][1]=r['presentations'][1],r['presentations'][0]
        self.reject(change)

    def test_reference_recapture(self):
        def change(r,w,t):w[8]['purpose']='CapturingReferences';r['presentations'][8]['purpose']='CapturingReferences'
        self.reject(change)

    def test_final_pass_cannot_be_permuted(self):
        self.reject(lambda r,w,t:w[12].update(input_index=2))

    def test_missing_last_primary_window(self):
        def change(r,w,t):w.pop();r['presentations'].pop()
        self.reject(change)

    def test_duplicate_trial_with_matching_coordinator(self):
        def change(r,w,t):
            w[2]['evidence']['observation']['specification']=copy.deepcopy(w[0]['evidence']['observation']['specification'])
            r['presentations'][2].update(run_id=r['presentations'][0]['run_id'],trial_id=r['presentations'][0]['trial_id'])
        self.reject(change)

    def test_wrong_barrier_and_peer_count(self):
        self.reject(lambda r,w,t:r['presentations'][8].update(before_reference_barrier=True))
        self.reject(lambda r,w,t:r['private_steps'][0].update(peer_transitions_applied=0))

    def test_one_ULP_source_pattern_change(self):
        def change(r,w,t):r['source_packet_selections'][0]['source_isi_s'][0]=math.nextafter(t[0]['original_row']['isi_s'][0],math.inf)
        self.reject(change)

    def test_missing_source_selection_and_false_rebuild(self):
        self.reject(lambda r,w,t:r['source_packet_selections'].pop())
        self.reject(lambda r,w,t:r['source_packet_selections'][1].update(source_rebuilt=False))

    def test_algorithm_restart_and_fabricated_classification(self):
        self.reject(lambda r,w,t:r['private_steps'][0].update(peer_algorithms_restarted=True))
        self.reject(lambda r,w,t:r.update(classifier_accepted=True))

    def test_different_closed_cohort_step_list(self):
        self.reject(lambda r,w,t:r.update(closed_training_cohort=dict(verified_private_steps=[])))

    def test_sequential_sessions_cannot_masquerade_as_round_robin(self):
        r,w,t=fixture()
        indices=list(range(8))+list(range(8,10))+list(range(12,16))+list(range(10,12))+list(range(16,20))
        w=[w[i] for i in indices];r['presentations']=[r['presentations'][i] for i in indices]
        steps=[r['private_steps'][i] for i in (0,2,1,3)]
        for i,step in enumerate(steps):step['step_serial']=str(i+1)
        r['private_steps']=steps
        r['cohort']['verified_private_steps']=steps;r['closed_training_cohort']['verified_private_steps']=steps
        with self.assertRaisesRegex(ValueError,'round_robin_among_receivers'):
            audit_managed_schedule(r,w,t)


if __name__=='__main__':unittest.main()
