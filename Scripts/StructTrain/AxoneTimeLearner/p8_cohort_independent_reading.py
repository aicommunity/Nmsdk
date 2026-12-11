"""Read one durable cohort archive through the qualified full local reader.

The caller supplies the Git-qualified560 reader context and the separately
bounded worker. No model execution, threshold selection or resource release.
Sealing and quantity settlement remain explicit caller responsibilities.
"""
from pathlib import Path
from p8_peer_closed_transport import read,record,save
import p8_cohort_case_archive as contract


def need(value,reason):
    if not value:raise ValueError('p8_cohort_independent_reading_'+reason)


def read_case(primary,output,*,parent_reader):
    primary=Path(primary);output=Path(output)
    need(output.is_dir() and not output.is_symlink() and not output.is_junction(),'private_existing_output')
    need(not output.is_relative_to(primary) and not primary.is_relative_to(output),'reading_cannot_modify_primary')
    status=contract.terminal(primary)
    need(status['publication_record_durable'] is True and status['original_scientific_owner_closed'] is True,
        'actual_durable_closed_scientific_case')
    save(output/'closed-archive-status.json',status)
    need(status['positive_closed_Native_evidence_complete'] is True,
        'incomplete_capture_is_retained_but_not_scientifically_accepted_or_replayed')
    binding=contract.bindings(primary/'cohort-binding.json');expected=binding['cases'][primary.name]
    configuration=primary/'inputs/runtime-case.json';condition=read(configuration)
    need(record(configuration)=={k:expected['admission']['runtime_case'][k] for k in ('bytes','sha256')},
        'same_exact_published_original_configuration')
    # Cal store references retain the producer's original absolute location.
    # The qualified relocation auditor checks the preserved bytes; nothing in
    # the archive is rewritten to suit the reading machine.
    original=Path(expected['origin_primary'])/'native-gate/native/P8ScientificCalStore'
    reading=parent_reader.read_parent(primary/'native-gate/native/P8ScientificTrainCal',condition,output,
        original_store_root=str(original))
    need(reading['whole_TrainCal_data_semantics_read'] is True and reading['case_id']==expected['case_id'] and
        reading['models_executed'] is reading['independent_Test_performed'] is reading['full_P8_accepted'] is False,
        'full_TrainCal_read_without_unearned_Test_or_program_completion')
    save(output/'independent-whole-TrainCal-reading.json',reading)
    need(contract.terminal(primary)==status,'entire_archive_status_unchanged_after_reading')
    return dict(complete=True,case_id=expected['case_id'],attempt_id=expected['attempt_id'],
        whole_TrainCal_semantics_read=True,training=reading['training'],calibration=reading['calibration'],
        Cal_dense_scalars=reading['Cal_dense_scalars'],models_executed=False,
        threshold_selected_by_reader=False,independent_Test_still_required=True,
        native_cold_import_still_required=True,seal_and_quantity_must_be_verified_separately=True,full_P8_accepted=False)
