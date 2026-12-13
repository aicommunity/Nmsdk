"""Complete managed interleaved Train/joint/Cal/export data reader.

Caller separately proves closed Native execution, exact inputs/runtime/claim,
sealed archive and quantity. This module does not run or import a model and
cannot replace independent Test/cold imports or full P8 acceptance.
"""
from pathlib import Path
from p8_scientific_parent_reading import need,Study,postcal_export,fresh_joint,read_calibrated_export
from p8_interleaved_training_reading import read_interleaved_primary
from p8_interleaved_receipt_reading import audit_managed_private_receipts


def read_parent(root,condition,output,*,original_store_root=None):
    need(original_store_root is None or type(original_store_root) is str,'explicit_original_store_root_string')
    need(condition['training_binding']['method']=='managed' and condition['schedule']=='safe_step_round_robin',
        'explicit_complete_managed_interleaved_reader')
    output=Path(output);need(output.is_dir(),'existing_own_output')
    study=Study(root);export=postcal_export(study,condition)
    initial=study.json('initial-fingerprints.json')
    train,physical=read_interleaved_primary(study,condition,output)
    # This reads every joint dense scalar and checks its before/after tree
    # against the last actual training image before using that final tree.
    joint,bindings=fresh_joint(study,train)
    report=study.json('training-report.json')
    receipt=audit_managed_private_receipts(train,report,final_tree_sha256=train.tree.sha)
    outcomes=[]
    for row in receipt['receivers']:
        numeric=row['numeric_journal']
        outcomes.append(dict(receiver_id=row['receiver_id'],**{k:numeric[k] for k in
            ('complete','state','exact','measured_exact','certificate_current','presentations','valid_observations','delay_edits','search_order_reimplemented')},
            peer_adoptions_read=numeric['peer_adoptions_read'],serialized_private_receipts_read=row['receipts']))
    training=dict(complete=True,windows=len(train.sequence),dense_scalars=train.scalars,receiver_outcomes=outcomes,
        terminal_packet_counts=train.terminal_packets,schedule=physical['schedule'],
        physical_peer_revision_and_numeric_journal_read=True,serialized_private_receipt_content_read=True,
        private_receipts=receipt['total_receipts'],normalization_changes_allowed=False,independent_Test_performed=False)
    result=read_calibrated_export(study,condition,train,training,joint,bindings,initial,export,
        training_windows=len(train.sequence),original_store_root=original_store_root)
    return dict(result,training_schedule='safe_step_round_robin',complete_managed_interleaved_data_semantics_read=True)
