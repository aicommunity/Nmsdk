"""Publish the one existing551 Train/Cal after its retained owner closes.

No new scientific execution, retry, physical claim or quantity reservation.
"""
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer554-source-01')


def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,OWN/filename)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value


support=module('P8_peer554_support','p8_peer_control_support.py')
transport=module('P8_peer554_transport','p8_peer_closed_transport.py')
publication=module('P8_peer554_publication','p8_peer_traincal_publication.py')
GIB=support.GIB
CASE='p8s_span100_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal551-n14-span100-r01-seq-01'
POLICY=dict(kind='axone_P8_peer554_closed_span100_publication',schema_version=1,node='RYZEN7-5825U',
    actual_parent_root='07086b5315c278d3fcee551fc2cccd35be76314d',actual_parent_bin='d6749de1bb6b0e727fcfde787be12c08eb402c2f',
    case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256='870f37cde1839b812905fd3590a657d36edccb53cdb5d8e6a2a1d3efecf6725c',
    expected_runtime_fingerprint='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c',
    native_ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
    execution_scope='P8_first_private_span100_TrainCal',first_claim_schema_version=2,
    expected_owner=dict(pid=296,creation_filetime='134414275279016222',job='Local\\AxoneWorker-86f67250-a411-4f77-98a3-f4efcf851197'),
    expected_Native=dict(pid=14596,creation_filetime='134414275486211376',job='Local\\TimeLearner-46e11bed-1f4f-406a-9bb1-f5cb5583871f'),
    owner_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
    native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    parent_primary_directory='p8-peer551-ryzen7-5825u-01',parent_source_directory='p8-peer551-source-01',
    parent_entry='run-span100-peer-traincal551.py',
    parent_workspace_entry='Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer551/run-span100-peer-traincal551.py',
    transport_name='peer-transport554.json',publication_directory='publication554',
    central_attempt_relative='NativeChecks/'+ATTEMPT,maximum_primary_bytes=8*GIB,maximum_files=50000,
    maximum_wait_seconds=118800,closed_control_helper_checks=10,
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
    positive_and_closed_negative_outcomes_retained=True,scientific_reading_attested=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=122400))
ctx=support.PeerControl(554,Path(__file__),POLICY,source_files=6)
publication.configure(ctx,support,transport,POLICY)


if __name__=='__main__':raise SystemExit(publication.main())
