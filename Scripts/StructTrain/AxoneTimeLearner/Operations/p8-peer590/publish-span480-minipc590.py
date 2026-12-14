"""Publish the one existing589 Train/Cal after its retained owner closes.

No new scientific execution, retry, physical claim or quantity reservation.
"""
import importlib.util
from pathlib import Path
import sys

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer590-source-01')


def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,OWN/filename)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value


support=module('P8_peer590_support','p8_peer_control_support.py')
transport=module('P8_peer590_transport','p8_peer_closed_transport.py')
publication=module('P8_peer590_publication','p8_minipc_traincal_publication.py')
GIB=support.GIB
CASE='p8s_span480_r01_same_o7_uniform_managed_seq'
ATTEMPT='p8-traincal583-n14-span480-r01-seq-01'
POLICY=dict(kind='axone_P8_peer590_closed_span480_MINIPC_publication',schema_version=1,node='MINIPC',
    actual_parent_root='4ab161867f481cabe437bca55435834345d337e5',actual_parent_bin='77a2eb36b2225f829238d95bd858b08478027aff',
    case_id=CASE,attempt_id=ATTEMPT,physical_execution_sha256='35b23993c419c29e47f530d3e93ea88738e355c9b0c9d2f556d89246d933ecb0',
    expected_runtime_fingerprint='c1a0ad778f91b386f3f33a463221dd321473da9ab97d4fbd2b1fcc85edbf8d6c',
    native_ID='AxoneP8ScientificTrainCal.ExecutesPublishedTrainingAndJointCalibration',
    execution_scope='P8_first_private_span480_TrainCal_MINIPC',first_claim_schema_version=2,
    closed_parent_controller_required=True,closed_controller_maximum_wait_seconds=120,
    expected_memory_checks=dict(bytes=5518,sha256='2180aa466b704f9124b3f498fad9aa315a3b47f59889773fadc4815f0d8ab58b'),
    closed_controller_helper_checks=5,
    expected_owner=dict(pid=13396,creation_filetime='134414596747226656',job='Local\\AxoneWorker-18fbb3c0-e835-42f6-9ec1-ebd623370cf3'),
    expected_Native=dict(pid=4940,creation_filetime='134414596899720635',job='Local\\TimeLearner-c160f70c-5217-4645-949a-55b3bf7cf8ea'),
    owner_limits=dict(memory_bytes=8*GIB,maximum_processes=32,maximum_wall_seconds=118800),
    native_limits=dict(memory_bytes=6*GIB,maximum_processes=16,maximum_wall_seconds=108000),
    parent_primary_directory='p8-peer589-minipc-01',parent_source_directory='p8-peer589-source-01',
    parent_entry='run-minipc-span480589.py',
    parent_workspace_entry='Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer589/run-minipc-span480589.py',
    transport_name='peer-transport590.json',publication_directory='publication590',
    central_attempt_relative='NativeChecks/'+ATTEMPT,maximum_primary_bytes=8*GIB,maximum_files=50000,
    maximum_wait_seconds=118800,closed_control_helper_checks=10,
    Native_allowed=False,models_allowed=False,compiler_allowed=False,new_claims_allowed=False,new_reservations_allowed=False,
    positive_and_closed_negative_outcomes_retained=True,scientific_reading_attested=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=122400))
ctx=support.PeerControl(590,Path(__file__),POLICY,source_files=6)
publication.configure(ctx,support,transport,POLICY)


if __name__=='__main__':raise SystemExit(publication.main())
