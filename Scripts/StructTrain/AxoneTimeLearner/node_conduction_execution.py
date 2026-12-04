"""Finite peer execution bindings; central claims/SQLite stay on server .15."""
from __future__ import annotations
import hashlib
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).parent))
import node_group_control as common
import node_conduction_binding as binding

ROOT=binding.ROOT;SCOPE=binding.SCOPE;LIMITS=binding.LIMITS
NODES=binding.NODES;ARCHIVE=common.ARCHIVE
SCRIPTS=common.SCRIPTS;BASE=common.BASE
PROTOCOL=BASE+'protocols/P1-operating-envelope-runtime-v1.json'
PRODUCERS=('node_conduction_binding.py','node_conduction_execution.py','node_conduction_admission.py',
    'Run-AxoneNodeConductionSlot.py','Run-AxoneNodeConductionGroup.py','Launch-AxoneNodeConduction.ps1',
    'node_group_control.py','node_archive_drive.py','windows_group_coordinator.py',
    'windows_group_reservation.py','windows_owned_worker.py','Run-AxoneMetadataWorker.py',
    'Finalize-Server15NodeConduction.py','Finalize-Server15NodeGroupControls.py','Seal-Server15Attempt.py')
need=common.need;read=common.read;write=common.write;record=common.record;reference=common.reference


def local(group):return Path(r'C:\Projects\nmsdk-axone-staging')/('p1-2afbe214-'+group['id'])
def registry(group):return Path(r'C:\Projects\nmsdk-axone-control')/('np1-'+group['id'])
def attempt(case_id,ids):return 'p1n-2afbe214-'+str(sorted(ids).index(case_id)).zfill(3)+'-01'
def group_label(group):return 'p1-node-2afbe214-'+group['id']+'-01'


def producer_files(group):
    rows=group['producer_records']
    need(len(rows)==len(PRODUCERS) and {r['workspace_path'] for r in rows}=={SCRIPTS+n for n in PRODUCERS},
        'node_p1_exact_producer_inventory')
    for r in rows:
        raw=(Path(__file__).parent/Path(r['workspace_path']).name).read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==r['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==r['canonical_lf_sha256'],
            'node_p1_producer_changed:'+r['workspace_path'])


def validate_group_schema(group):
    need(group['kind']=='axone_node_conduction_dispatch' and type(group['schema_version']) is int and group['schema_version']==1 and
        group['compiled_root_commit']==ROOT and group['execution_profile']==SCOPE and group['execution_limits']==LIMITS and
        re.fullmatch('[0-9a-f]{40}',group['producer_root_commit']) and
        NODES[group['node_tag']]==group['execution_node'],'node_p1_dispatch_scope')
    declared=group['binding_group'];slots=group['slots']
    need(declared['kind']=='axone_node_conduction_group_binding' and declared['compiled_root_commit']==ROOT and
        declared['id']==group['id'] and declared['node']==group['node_tag'] and declared['execution_limits']==LIMITS and
        declared['runtime_execution_allowed'] is False and group['runtime_execution_allowed'] is True and
        [r['case_id'] for r in slots]==declared['condition_ids'] and len(slots) in (8,10) and
        len({r['attempt_id'] for r in slots})==len(slots),'node_p1_exact_declared_group')
    producer_files(group)


def validate_group(group):
    validate_group_schema(group)
    need(group['execution_node']==socket.gethostname().upper(),'node_p1_actual_execution_host')


def scientific_binding(data,path,*,group,case_id,attempt_id):
    """Verify a central immutable claim snapshot, never a peer SQLite database."""
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    from Scripts.StructTrain.AxoneTimeLearner import conduction_operating_envelope as envelope
    value=read(path);config_path=reference(data,value['configuration']);config=read(config_path)
    need(value['kind']=='axone_node_conduction_scientific_binding' and value['schema_version']==1 and
        value['producer_root_commit']==group['producer_root_commit'] and value['group_id']==group['id'] and
        value['case_id']==case_id and value['attempt_id']==attempt_id,'node_p1_scientific_binding_scope')
    need(config['kind']=='axone_node_conduction_condition_binding' and config['compiled_root_commit']==ROOT and
        config['execution_profile']==SCOPE and config['execution_node']==group['execution_node'] and
        config['group_id']==group['id'] and config['condition_id']==case_id and config['execution_limits']==LIMITS and
        config['runtime_execution_allowed'] is False and config['primary_claim_acquired'] is False,
        'node_p1_original_published_binding')
    expected=next(r for r in group['binding_group']['configuration_records'] if r['workspace_path'].endswith('/'+case_id+'.json'))
    raw=config_path.read_bytes().replace(b'\r\n',b'\n')
    need(len(raw)==expected['canonical_lf_bytes'] and hashlib.sha256(raw).hexdigest()==expected['canonical_lf_sha256'],
        'node_p1_configuration_differs_from_published_binding')
    ref=config['source_condition_record'];source=common.sdk()
    need(ref['workspace_path']==envelope.DIRECTORY+'cases/'+case_id+'.json' and
        envelope.source_record(source,ref['workspace_path'])==ref and read(source/ref['workspace_path'])==config['source_condition'] and
        config['selected_test_id']==envelope.PREFIX+case_id,'node_p1_original_scientific_condition_changed')
    key,identity=claims.identity(config['source_condition'],config['primary_identity']['production_library_trees'],
        config['primary_identity']['producer_cpp_sha256'])
    need(key==config['primary_identity_key'] and identity==config['primary_identity'],'node_p1_scientific_identity_changed')
    actual_git=shutil.which('git');need(actual_git is not None,'node_p1_actual_git_required')
    actual_trees={m:subprocess.check_output([actual_git,'-C',str(source/m),
        'rev-parse','HEAD^{tree}'],creationflags=0x08000000).decode().strip() for m in ('Libraries/Nmsdk-PulseLib','Rdk')}
    need(identity['production_library_trees']==actual_trees and identity['producer_cpp_sha256']==
        envelope.source_record(source,'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp')['canonical_lf_sha256'],
        'node_p1_claim_implementation_differs_from_actual_source')
    claim_path=reference(data,value['primary_claim_snapshot']);claim=read(claim_path)
    need(claim['kind']=='axone_conduction_primary_claim' and claim['schema_version']==1 and claim['claim_key']==key and
        claim['primary_identity']==identity and claim['root_commit_at_dispatch']==ROOT and claim['attempt_id']==attempt_id and
        claim['metadata_change_releases_claim'] is False and claim['expiry_releases_claim'] is False and
        value['central_claim_authority']['record']==record(claim_path) and
        value['central_claim_authority']['path']==str(Path(config['permanent_claim_directory'])/key/'claim.json'),
        'node_p1_central_permanent_claim_snapshot')
    ticket_path=reference(data,value['capacity_ticket']);ticket=read(ticket_path)
    need(ticket['kind']=='axone_main_disk_reservation' and ticket['attempt_id']==attempt_id and ticket['case_id']==case_id and
        ticket['root_commit']==ROOT and ticket['purpose']=='native' and ticket['storage_id']==ARCHIVE and
        ticket['volume_serial']=='CC129017' and ticket['reserved_bytes']==LIMITS['reserved_primary_bytes'],
        'node_p1_central_capacity_ticket')
    qualification=config['node_qualification']
    pointer=read(reference(data,qualification['analysis_pointer']))
    need(pointer['status']['analysis_complete'] is True and pointer['manifest']['sha256']==qualification['analysis_manifest_sha256'],
        'node_p1_qualification_pointer')
    qualified=read(reference(data,qualification['analysis_result']));binding.qualified_node(qualified,group['node_tag'])
    metadata=read(reference(data,config['metadata_admission']))
    need(metadata['status']['native_checks_passed'] is True,'node_p1_metadata_admission')
    return config,value
