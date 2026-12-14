"""Full physical Train-window reading for managed interleaving, not acceptance.

Uses the same dense/source/terminal/receiver/owned-tree checks as sequential
training. It deliberately does not call the sequential journal verifier on
peer-changing revisions. Peer transactions and certificates remain mandatory
before any complete independent TrainCal result may be issued.
"""
import copy
from p8_scientific_parent_reading import PhysicalTrainStream,need
from p8_interleaved_schedule_reading import audit_managed_schedule


class InterleavedManagedPhysicalStream(PhysicalTrainStream):
    method_names=frozenset({'managed'})

    def __init__(self,condition,initial,output):
        super().__init__(condition,initial,output,schedule_profile='current_interleaved_managed_v1')
        self.global_captures=[];self.initial_descriptors={}

    def consume(self,root,value):
        checked=super().consume(root,value)
        rid=value['receiver_id'];capture=self.captures[rid][-1]
        self.initial_descriptors.setdefault(rid,copy.deepcopy(value['identity']))
        self.global_captures.append(dict(ordinal=len(self.sequence)-1,receiver_id=rid,
            revision=capture['revision'],own_epoch=capture['epoch'],tree_sha256=self.tree.sha,
            tree_delays=dict(self.tree.previous)))
        return checked


def schedule_window(value):
    """Keep the complete journal projection without retaining all JSON images."""
    observation=value['evidence']['observation'];spec=observation['specification']
    return dict(**{k:value[k] for k in ('receiver_id','purpose','input_index','capture_complete','packet_preserved')},
        evidence=dict(observation=dict(valid=observation['valid'],
            specification={k:spec[k] for k in ('run_id','trial_id')})))


def read_interleaved_primary(study,condition,output):
    need(condition['training_binding']['method']=='managed' and condition['schedule']=='safe_step_round_robin',
        'explicit_managed_interleaved_primary')
    stream=InterleavedManagedPhysicalStream(condition,study.json('initial-fingerprints.json'),output)
    references=study.json('training-windows.json')['windows']
    need(type(references) is list and 4*len(stream.ids)<len(references)<=128*len(stream.ids) and
        len(references)==study.summary['training_windows'],'whole_interleaved_primary_window_inventory')
    projection=[]
    for ordinal,reference in enumerate(references):
        need(reference==study.named('train'+str(ordinal)+'.json'),'ordered_exact_interleaved_artifacts')
        value=study.json('train'+str(ordinal)+'.json')
        checked=stream.consume(study.root,value)
        need(set(value['traces'])=={'samples','dense'} and checked['scalars']>0,'managed_dense_without_feedback_stream')
        study.accept_frame(value['traces']['dense']);projection.append(schedule_window(value))
    report=study.json('training-report.json')
    schedule=audit_managed_schedule(report,projection,stream.targets)
    return stream,dict(complete=True,physical_training_windows=len(stream.sequence),dense_scalars=stream.scalars,
        terminal_packet_counts=stream.terminal_packets,schedule=schedule,
        all_training_dense_samples_read=True,peer_revision_semantics_read=False,
        managed_transactions_and_certificates_read=False,joint_Cal_export_read=False,
        scientific_TrainCal_accepted=False,Native_executed=False)