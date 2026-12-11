"""Publish the one first local568 Train/Cal after whole owner/controller close.

No new scientific execution, retry, physical claim or quantity reservation.
"""
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer569-source-01')


def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,OWN/filename)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value


support=module('P8_peer569_support','p8_peer_control_support.py')
transport=module('P8_peer569_transport','p8_peer_closed_transport.py')
publication=module('P8_peer569_publication','p8_peer_traincal_publication.py')
GIB=support.GIB
CASE='p8s_span25_r01_same_o7_uniform_teacher_plastic_seq'
ATTEMPT='p8-local567-n14-span25-r01-teacher-plastic-01'
POLICY=dict(kind='axone_P8_peer569_closed_local25_publication',schema_version=1,node='RYZEN7-5825U',
    actual_parent_root='b6d5d99d31c5a32f7250e6a5b1db18326c9c1fa0',actual_parent_bin='56f2e5043feef6018f6b5b61f024f5c99d819b20',
    case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256='805326341f0c6ef0c94a86bfff36ca574b2ce33b49b076aa83c1d05e2debf0d9',
    expected_runtime_fingerprint='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c',
    native_ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
    execution_scope='P8_first_private_span25_teacher_plastic_cohost_TrainCal',first_claim_schema_version=2,
    execution_result_kind='axone_windows_peer_cohost_p8_local_traincal_native_gate',
    closed_parent_controller_required=True,closed_controller_maximum_wait_seconds=120,
    expected_cohost_checks=dict(bytes=11069,sha256='1fbcf7d27a15faafd504bc1b7747ffa2917750c2262d594420a547e4a5502f6c'),
    expected_owner=dict(pid=16084,creation_filetime='134414400230195794',job='Local\\AxoneWorker-4a36be7a-4b18-4a77-b5da-3b07cfa1aa3e'),
    expected_Native=dict(pid=20560,creation_filetime='134414400340695609',job='Local\\TimeLearner-64ab2c60-13f5-4259-b929-cabcf97475ad'),
    owner_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
    native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    parent_primary_directory='p8-peer568-ryzen7-5825u-01',parent_source_directory='p8-peer568-source-01',
    parent_entry='run-first-local-cohost568.py',
    parent_workspace_entry='Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer568/run-first-local-cohost568.py',
    transport_name='peer-transport569.json',publication_directory='publication569',
    central_attempt_relative='NativeChecks/'+ATTEMPT,maximum_primary_bytes=8*GIB,maximum_files=50000,
    maximum_wait_seconds=118800,closed_control_helper_checks=15,
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
    positive_and_closed_negative_outcomes_retained=True,scientific_reading_attested=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=122400))
ctx=support.PeerControl(569,Path(__file__),POLICY,source_files=6)
publication.configure(ctx,support,transport,POLICY)


if __name__=='__main__':raise SystemExit(publication.main())
