"""Synthetic peer-ledger fixtures; never Native or scientific acceptance."""
import copy
from types import SimpleNamespace
import unittest
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest
from p8_interleaved_peer_reading import audit_managed_peers


def fixture(count=2):
    ids=['R'+str(i) for i in range(count)];tree='0'*64;tree_number=0
    descriptors={rid:dict(tree_sha256=tree,receiver_sha256=format(i+100,'064x'),source=dict(analytic_fixture=True),paths=[rid]) for i,rid in enumerate(ids)}
    def revision(rid):
        value=copy.deepcopy(descriptors[rid]);value['tree_sha256']=tree;return digest(value)
    captures={rid:[] for rid in ids};epochs={rid:0 for rid in ids};totals={rid:0 for rid in ids}
    current={rid:revision(rid) for rid in ids};peers={rid:[] for rid in ids};timeline=[];steps=[]
    def window(rid,purpose,index):
        rev=revision(rid);ordinal=len(timeline)
        captures[rid].append(dict(valid=True,epoch=epochs[rid],revision=rev,purpose=purpose,input=index,trial=(rid,str(ordinal))))
        timeline.append(dict(ordinal=ordinal,receiver_id=rid,own_epoch=epochs[rid],tree_sha256=tree,revision=rev))
        totals[rid]+=1
    for i in range(4):
        for rid in ids:window(rid,'CapturingReferences',i)
    plan=[(rid,True) for rid in ids]+[(rid,False) for rid in ids[:-1]]+[(ids[-1],True),(ids[-1],False)]
    for actor,edit in plan:
        if edit:window(actor,'MeasuringAnchor',3);window(actor,'MeasuringInput',0)
        else:
            for i in range(4):window(actor,'FinalVerification',i)
        if edit:
            tree_number+=1;tree=format(tree_number,'064x');epochs[actor]+=1
        current[actor]=revision(actor)
        for rid in ids:
            if rid==actor:continue
            peers[rid].append(dict(before_revision=current[rid],after_revision=revision(rid),own_epoch=epochs[rid],
                requested=totals[rid],actual=totals[rid],completed=totals[rid],references_recaptured=False,
                search_restarted=False,certificate_rewritten=False))
            current[rid]=revision(rid)
        steps.append(dict(receiver_id=actor,actual_actor_presentations=2 if edit else 4,step_serial=str(len(steps)+1),
            tree_changed=edit,receiving_bank_changed=False,peer_transitions_applied=count-1))
    sessions=[]
    for rid in ids:
        last=captures[rid][-1]
        training=dict(kind='axone_managed_training_attempt',schema_version=1,state='Exact',peer_transitions=peers[rid],
            model_epoch=epochs[rid],current_model_revision=current[rid],requested_presentations=totals[rid],
            actual_presentations=totals[rid],completed_observations=totals[rid],
            final_certificate=dict(model_revision=last['revision'],model_epoch=last['epoch'],
                reference_model_revision=captures[rid][0]['revision'],reference_model_epoch=0))
        sessions.append(dict(receiver_id=rid,stage='before_detach',presentation_open=False,private_mutation_open=False,
            private_mutation_recovery_required=False,classifier_accepted=False,training=training))
    stream=SimpleNamespace(schedule_profile='current_interleaved_managed_v1',ids=ids,initial_descriptors=descriptors,
        captures=captures,global_captures=timeline,sequence=[v['receiver_id'] for v in timeline])
    report=dict(private_steps=steps,cohort=dict(attached=False,controllers_remaining=0,helpers_remaining=0,sessions=sessions))
    return stream,report,tree


class ManagedPeerReadingTests(unittest.TestCase):
    def test_all_rosters_and_frozen_terminal_certificate(self):
        for count in (1,2,4,8,16):
            with self.subTest(receivers=count):
                stream,report,tree=fixture(count);result=audit_managed_peers(stream,report,final_tree_sha256=tree)
                self.assertEqual(result['total_peer_adoptions'],len(report['private_steps'])*(count-1))
                self.assertFalse(result['scientific_TrainCal_accepted'])
                if count>1:self.assertNotEqual(result['receivers'][0]['certificate_model_revision'],result['receivers'][0]['final_model_revision'])

    def reject(self,change):
        stream,report,tree=fixture();change(stream,report)
        with self.assertRaises((ValueError,KeyError)):audit_managed_peers(stream,report,final_tree_sha256=tree)

    def test_wrong_before_or_after_revision(self):
        for key in ('before_revision','after_revision'):
            self.reject(lambda s,r:r['cohort']['sessions'][0]['training']['peer_transitions'][0].update({key:'f'*64}))

    def test_foreign_update_cannot_advance_own_epoch(self):
        self.reject(lambda s,r:r['cohort']['sessions'][0]['training']['peer_transitions'][0].update(own_epoch=9))

    def test_requested_actual_completed_counters_are_independent(self):
        for key in ('requested','actual','completed'):
            self.reject(lambda s,r:r['cohort']['sessions'][0]['training']['peer_transitions'][0].update({key:99}))

    def test_missing_noop_adoption_is_not_optional(self):
        self.reject(lambda s,r:r['cohort']['sessions'][0]['training']['peer_transitions'].pop())

    def test_frozen_certificate_cannot_be_rebased_to_new_tree(self):
        def change(s,r):
            value=r['cohort']['sessions'][0]['training'];value['final_certificate']['model_revision']=value['current_model_revision']
        self.reject(change)

    def test_original_reference_revision_cannot_be_replaced(self):
        self.reject(lambda s,r:r['cohort']['sessions'][0]['training']['final_certificate'].update(reference_model_revision='f'*64))

    def test_algorithm_restart_flag(self):
        self.reject(lambda s,r:r['cohort']['sessions'][0]['training']['peer_transitions'][0].update(search_restarted=True))

    def test_step_tree_change_must_be_observed(self):
        self.reject(lambda s,r:r['private_steps'][0].update(tree_changed=False))

    def test_fabricated_physical_epoch(self):
        self.reject(lambda s,r:s.global_captures[8].update(own_epoch=42))

    def test_stale_terminal_revision_and_epoch(self):
        for key,value in (('current_model_revision','f'*64),('model_epoch',42)):
            self.reject(lambda s,r:r['cohort']['sessions'][0]['training'].update({key:value}))

    def test_unclosed_or_missing_receiver_session(self):
        self.reject(lambda s,r:r['cohort'].update(attached=True))
        self.reject(lambda s,r:r['cohort']['sessions'].pop())

    def test_unknown_profile(self):
        self.reject(lambda s,r:setattr(s,'schedule_profile','unchecked'))


if __name__=='__main__':unittest.main()