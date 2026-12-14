"""Pure pre-claim checks for the original647 managed R2 schedule pair.

This module never allocates capacity, creates a claim or starts a process.
The caller must additionally verify closed647 provenance, Git blobs, actual
ticket bytes/current allocation, runtime, receiver and reader646 context.
Passing these checks alone is not permission to execute a scientific case.
"""
import hashlib
import json
from pathlib import PureWindowsPath

GIB = 1024 ** 3
FP = 'c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c'
NATIVE = dict(memory_bytes=6*GIB, maximum_processes=16, maximum_wall_seconds=187200)
CHILD = dict(memory_bytes=8*GIB, maximum_processes=32, maximum_wall_seconds=198000)
PRIMARY = dict(maximum_primary_bytes=6*GIB, maximum_log_bytes=64*1024**2,
               minimum_free_bytes=64*GIB, guard_poll_seconds=1.)
ROOT = PureWindowsPath(r'E:\Nmsdk-AxoneTimeLearner-Data')
POOL = PureWindowsPath(r'C:\Projects\nmsdk-axone-control\bound-runtime-control-primary-capacity-v1')
CASES = {
    'seq': ('complete_sessions',
            'cbf78575b95b9433259526ba34cacdcb90ce629f6a77864dbff5c09bc0c9bccf',
            43039, '891e1369d9ebd9ab1b3b7d034e388f37f380956726ed8bafdf104fa580c3e397'),
    'roundrobin': ('safe_step_round_robin',
                  'e4056def5fda3c16ae5d9c293bb79bdf9dcef7f02ecdd5f49d53016804ec0307',
                  43084, '1c9685c9fbc033df37b672496e69ccbdeea9080e7bbeef5c95ad32d71e3b9ade'),
}


def need(condition, reason):
    if not condition:
        raise ValueError('p8_original_R2_' + reason)


def validate_case(admission, raw, label, *, claim_exists):
    """Check immutable actual config and its semantic admission; no I/O."""
    need(label in CASES, 'declared_schedule_only')
    need(claim_exists is False, 'first_claim_absent')
    schedule, key, size, digest = CASES[label]
    need(type(raw) is bytes and len(raw) == size and
         hashlib.sha256(raw).hexdigest() == digest, 'exact647_configuration_bytes')
    a = admission
    case = 'p8s_span25_r02_cyclic_o0_uniform_managed_' + label
    attempt = 'p8-traincal647-n15-span25-r02-managed-' + label + '-01'
    need(a['complete'] is True and a['case_id'] == case and a['attempt_id'] == attempt and
         a['execution_node'] == 'AQUA3060' and a['label'] == label and a['schedule'] == schedule and
         a['physical_execution_sha256'] == key, 'original_case_identity')
    need(a['producer_root'] == '6ca975b0dcc250216553c1633c20fb4ed451f280' and
         a['producer_bin'] == '7f8ad950cb16746e8416dc4077c933078f32f51f', 'original647_producer')
    need(a['native_limits'] == NATIVE and a['outer_limits'] == CHILD and
         a['primary_limits'] == PRIMARY and a['scientific_runtime_fingerprint'] == FP and
         a['execution_SDK_root'] == 'fd6950fad4623217ed9661ad6aca8c5d676f0c8e' and
         a['native_ID'] == 'AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
         'original_longwall_runtime_and_limits')
    for field in ('first_claim_consumed', 'independent_Test_admitted', 'automatic_retry_allowed',
                  'scientific_dispatch_admitted', 'full_P8_accepted'):
        need(a[field] is False, 'no_implicit_authority_' + field)
    need(PureWindowsPath(a['first_claim']) == ROOT/'PrimaryClaims/P8PrivateTrainCal'/key/'first-native-claim.json',
         'original_claim_realm')
    workspace = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/actual-TrainCal-inputs-v1/' + case + '-647.json'
    need(a['generated_config_workspace_path'] == workspace and
         a['runtime_case']['bytes'] == size and a['runtime_case']['sha256'] == digest,
         'original_published_Git_configuration')
    value = json.loads(raw)
    need(value['id'] == value['native_case_id'] == case and value['native_attempt_id'] == attempt and
         value['schedule'] == schedule and value['planned_physical_execution_sha256'] == key and
         value['runtime_execution_allowed'] is True and value['independent_Test_available_to_training'] is False,
         'actual_configuration_identity')
    capacity = a['central_capacity_admission']; ticket = capacity['ticket']
    need(value['actual_resource_ticket'] == capacity and ticket['attempt_id'] == attempt and
         ticket['case_id'] == case and ticket['reserved_bytes'] == 8*GIB and ticket['purpose'] == 'native' and
         ticket['root_commit'] == '686dbaf1267f2844f9eab939038617f0e9f7ae5c' and
         ticket['storage_id'] == '7d37d9df-beda-4bdd-9cc2-7068e364f154' and
         ticket['volume_serial'] == 'CC129017' and PureWindowsPath(ticket['registry_directory']) == POOL and
         PureWindowsPath(ticket['disk_root']) == ROOT, 'same_original_reserved_ticket')
    b = value['training_binding']
    need(b['M'] == 4 and b['frequency_hz'] == 20000 and b['receiver_count'] == 2 and b['span_ms'] == 25 and
         b['method'] == 'managed' and b['initial'] == 'uniform' and
         [r['target_sample_id'] for r in b['receiver_targets']] == ['matrix_0', 'matrix_1'],
         'original_M4_two_targets')
    need(a['reader646_inventory']['bytes'] == 10009 and a['reader646_inventory']['sha256'] ==
         '3d55af344f264feb1d2f8d0eb3ec6543f7f443941c36f3b80ea29dc509ef91a6',
         'qualified_full_reader_inventory')
    return value


def validate_pair(rows):
    """Require both original schedules with the same Train/Cal/Test inputs.

    rows are (admission, exact raw config, label, observed_claim_exists).
    Filesystem observations and provenance remain the caller's responsibility.
    """
    need(len(rows) == 2 and {r[2] for r in rows} == set(CASES), 'exact_two_schedule_roster')
    values = [validate_case(a, raw, label, claim_exists=exists) for a, raw, label, exists in rows]
    for field in ('training_binding', 'calibration_declaration', 'source_evaluation_record'):
        need(values[0][field] == values[1][field], 'same_pair_' + field)
    need(values[0]['planned_physical_execution_sha256'] != values[1]['planned_physical_execution_sha256'],
         'distinct_physical_claims')
    return values
