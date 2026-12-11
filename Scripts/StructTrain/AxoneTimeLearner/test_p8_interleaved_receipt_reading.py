"""Synthetic receipt cross-checks, never Native or scientific acceptance."""
import unittest
from test_p8_interleaved_managed_journal import fixture as numeric_fixture
from p8_interleaved_receipt_reading import audit_managed_private_receipts


def fixture(count=2):
    stream,report,tree=numeric_fixture(count)
    sessions={row['receiver_id']:row for row in report['cohort']['sessions']}
    for rid,row in sessions.items():row['training']['run_id']=rid;row['private_mutation_receipts']=[]
    position=4*count
    for step in report['private_steps']:
        actor=step['receiver_id'];size=step['actual_actor_presentations']
        before=stream.global_captures[position]['tree_sha256']
        after=stream.global_captures[position+size]['tree_sha256'] if position+size<len(stream.global_captures) else tree
        step.update(physical_clock_at_adoption='1500050',private_receipts=[])
        if before!=after:
            value=dict(kind='axone_committed_private_mutation_receipt',schema_version=1,transaction='terminal_delays',committed=True,
                run_id=actor,session_serial='1',sequence=str(len(sessions[actor]['private_mutation_receipts'])+1),
                physical_clock='1500050',frequency=20000,controller_version=2,before_tree=before,after_tree=after,
                before_receiver=stream.initial_descriptors[actor]['receiver_sha256'],after_receiver=stream.initial_descriptors[actor]['receiver_sha256'],
                physical_parameters_changed=True,peer_adoption_authorized=False,native_execution_attested=False)
            step['private_receipts'].append(value);sessions[actor]['private_mutation_receipts'].append(value)
        position+=size
    return stream,report,tree


class ManagedReceiptReadingTests(unittest.TestCase):
    def test_all_rosters_and_no_unearned_acceptance(self):
        for count in (1,2,4,8,16):
            s,r,t=fixture(count);value=audit_managed_private_receipts(s,r,final_tree_sha256=t)
            self.assertEqual(value['total_receipts'],count+1)
            self.assertFalse(value['scientific_TrainCal_accepted']);self.assertFalse(value['Native_execution_attested_by_receipts'])

    def reject(self,change):
        s,r,t=fixture();change(s,r)
        with self.assertRaises((ValueError,KeyError)):audit_managed_private_receipts(s,r,final_tree_sha256=t)

    def test_wrong_tree_or_receiver(self):
        for key in ('before_tree','after_tree','before_receiver','after_receiver'):
            self.reject(lambda s,r:r['private_steps'][0]['private_receipts'][0].update({key:'f'*64}))

    def test_wrong_session_sequence_or_run(self):
        for key,value in (('session_serial','2'),('sequence','2'),('run_id','foreign')):
            self.reject(lambda s,r:r['private_steps'][0]['private_receipts'][0].update({key:value}))

    def test_wrong_clock_frequency_or_controller(self):
        for key,value in (('physical_clock','1500000'),('frequency',1000),('controller_version',3)):
            self.reject(lambda s,r:r['private_steps'][0]['private_receipts'][0].update({key:value}))
        self.reject(lambda s,r:r['private_steps'][0].update(physical_clock_at_adoption='1500000'))

    def test_bank_or_uncommitted_receipt(self):
        self.reject(lambda s,r:r['private_steps'][0]['private_receipts'][0].update(transaction='receiving_banks'))
        self.reject(lambda s,r:r['private_steps'][0]['private_receipts'][0].update(committed=False))

    def test_missing_receipt_and_extra_noop_receipt(self):
        self.reject(lambda s,r:r['private_steps'][0]['private_receipts'].clear())
        def change(s,r):r['private_steps'][2]['private_receipts'].append(r['private_steps'][0]['private_receipts'][0])
        self.reject(change)

    def test_controller_history_cannot_omit_or_duplicate(self):
        self.reject(lambda s,r:r['cohort']['sessions'][0]['private_mutation_receipts'].clear())
        self.reject(lambda s,r:r['cohort']['sessions'][0]['private_mutation_receipts'].extend(r['cohort']['sessions'][0]['private_mutation_receipts'][:]))

    def test_serialized_receipt_does_not_authorize_peer_or_Native(self):
        for key in ('peer_adoption_authorized','native_execution_attested'):
            self.reject(lambda s,r:r['private_steps'][0]['private_receipts'][0].update({key:True}))


if __name__=='__main__':unittest.main()