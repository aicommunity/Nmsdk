"""Explicit external P5 control tickets for the unchanged SDK qualification Gate."""
from pathlib import Path
import subprocess
import frozen_m4_control_metadata as h
from Scripts.StructTrain.AxoneTimeLearner import native_group_admission as common
from Scripts.StructTrain.AxoneTimeLearner.windows_group_reservation import load, private, record, write

GIB = 1024**3
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\2d04abb4')
PROTOCOL = D / 'Reviews/frozen-m4-control293-source-01/protocol.json'
PROTOCOL_RECORD = dict(bytes=970351, sha256='65a0103ec45c5e184fad992d16bf90c5583aa90e586ec0d67a96f118ae9ccb43')
BIN = '43c27c29bd076eed43be36a114bc48f23c4e66d3'
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value, reason):
    if not value: raise ValueError('external_m4_control_' + reason)


def external_protocol_valid(path, selected):
    """The intentional external location is byte-bound to qualified published293.

    This function does not authorize dispatch. It binds the old qualification
    experiment and its new immutable metadata; a qualified caller must still
    own the node/native boundary and a fresh execution declaration.
    """
    path = private(path).resolve(strict=True)
    need(path == PROTOCOL.resolve(strict=True) and selected == h.TEST, 'pinned_external_protocol')
    actual = record(path)
    need({k:actual[k] for k in ('bytes','sha256')} == PROTOCOL_RECORD, 'external_protocol_bytes')
    recipe = load(path); binding = recipe.get('external_metadata_binding', {})
    need(recipe['kind']=='axone_local_m4_observer_control_contract' and
        recipe['protocol_id']=='P5-local-m4-observer-control-v3' and recipe['expected_test_ids']==[h.TEST] and
        recipe['execution_limits']==h.LIMITS and recipe['capacity_policy']['registry_directory']==h.REGISTRY,
        'frozen_experiment_or_limits')
    need(binding.get('kind')==h.PROFILE and binding.get('compiled_root_commit')==h.ROOT and
        binding.get('producer_root_commit')=='24eb677b32396308ae5d7c2e8caf814c81f4ec09' and
        binding.get('compiled_sdk_unchanged') is True and binding.get('scientific_parameters_changed') is False and
        binding.get('old_reservations_released') is False and binding.get('external_dispatcher_required') is True,
        'external_profile_provenance')
    proof_path = D/'Reviews/frozen-m4-control293-source-01/verification.json'
    proof, owner = load(proof_path), load(C/'frozen-m4-control293-owner-01/result.json')
    job = owner['owned_job']
    need(owner['finished'] is True and owner['complete'] is True and owner['verification']==record(proof_path) and
        job['execution']=='completed' and job['validity']=='valid' and job['returncode']==0 and
        job['all_processes_closed'] is True and job['descendants_terminated'] is False,
        'original293_owned_qualification')
    need(proof['finished'] is True and proof['complete'] is True and proof['protocol']==PROTOCOL_RECORD and
        proof['all_five_sdks_unchanged'] is True and proof['runtime_execution_allowed'] is False and
        proof['source_tests']==dict(tests_run=12,failures=0,errors=0,skipped=0), 'original293_preparation')
    raw = subprocess.check_output([GIT,'-C',r'C:\Projects\nmsdk-axone-timelearner\Bin','show',
        BIN+':'+h.WORKSPACE.removeprefix('Bin/')+'protocol.json'],creationflags=0x08000000)
    need(raw==path.read_bytes(), 'published_external_protocol')
    return recipe


def slot_entry():
    # The explicit slot is part of the next dispatcher; no fallback to the old
    # slot's incidental acceptance of an absolute protocol_workspace_path.
    return Path(__file__).with_name('run_frozen_m4_control_slot.py').resolve(strict=True)


def worker_arguments(request_path, ordinal):
    return ['--request',str(request_path),'--native-group-ticket','../native-'+str(ordinal)+'.json']


def specifications_valid(specifications, manifest, requests):
    workers=manifest['workers']
    need(1<=len(workers)<=10 and set(specifications)==set(requests)=={w['case_id'] for w in workers},'exact_inventory')
    roots=set();runtimes=[];outputs=[]
    for ordinal,worker in enumerate(workers):
        case=worker['case_id'];need(case=='parallel_'+str(ordinal),'ordered_parallel_slots')
        item=specifications[case]
        need(set(item)=={'source_root','source_root_commit','data_root','archive_id','runtime','protocol',
            'test_id','output','memory_bytes','wall_seconds'},'specification_fields')
        source=private(item['source_root']).resolve(strict=True);data=private(item['data_root']).resolve(strict=True)
        runtime=private(item['runtime']).resolve(strict=True);output=private(item['output'])
        protocol=private(item['protocol']).resolve(strict=True);external_protocol_valid(protocol,item['test_id'])
        need(item['source_root_commit']==h.ROOT and item['archive_id']=='7d37d9df-beda-4bdd-9cc2-7068e364f154' and
            item['test_id']==h.TEST,'compiled_control_identity')
        need(runtime==data/'Runtime'/('ngc-2d04abb4-p'+str(ordinal)) and
            output==data/'NativeChecks'/('ngc-2d04abb4-p'+str(ordinal)+'-01') and
            not source.is_relative_to(runtime) and not runtime.is_relative_to(source) and
            not output.is_relative_to(runtime) and not runtime.is_relative_to(output),'private_runtime_and_output')
        need(item['memory_bytes']==GIB and item['wall_seconds']==3600 and
            worker['memory_bytes']==5*GIB//4 and worker['maximum_processes']==8 and
            worker['maximum_wall_seconds']==4200,'explicit_resource_profile')
        need(worker['entry']==record(slot_entry()) and worker['arguments']==worker_arguments(requests[case],ordinal),
            'exact_registered_entry_and_arguments')
        need(not any(runtime==p or runtime.is_relative_to(p) or p.is_relative_to(runtime) for p in runtimes) and
            not any(output==p or output.is_relative_to(p) or p.is_relative_to(output) for p in outputs),'overlapping_slots')
        roots.add((str(source),str(data),str(protocol),item['source_root_commit']));runtimes.append(runtime);outputs.append(output)
    need(len(roots)==1,'mixed_source_data_or_protocol')


def prepare_tickets(reservation, manifest, specifications, requests):
    """Issue unchanged schema1 qualification tickets after explicit new validation.

    The frozen common.admit remains responsible for live owner/worker kernel
    identity, actual membership, registry lock, immutable attachments and bytes.
    Only the old metadata-location preparation restriction is replaced here.
    """
    specifications_valid(specifications,manifest,requests)
    cap=reservation.capability
    need(cap['maximum_workers']==10 and cap['memory_capacity_bytes']==13*GIB and
        cap['coordinator_memory_bytes']==GIB//2 and cap['minimum_free_memory_bytes']>=4*GIB,
        'aggregate_resource_profile')
    directory=reservation.directory/'groups'/manifest['group_id'];paths={}
    for ordinal,worker in enumerate(manifest['workers']):
        case=worker['case_id'];spec=specifications[case]
        rt=directory/('runtime-'+str(ordinal)+'.json');write(rt,common.inventory(spec['runtime']))
        path=directory/('native-'+str(ordinal)+'.json')
        ticket=dict(kind=common.KIND,schema_version=1,execution_scope=common.SCOPE,group_id=manifest['group_id'],
            registry_directory=str(reservation.directory),case_id=case,
            source_root=str(Path(spec['source_root']).resolve(strict=True)),source_root_commit=spec['source_root_commit'],
            data_root=str(Path(spec['data_root']).resolve(strict=True)),archive_id=spec['archive_id'],
            runtime_directory=str(Path(spec['runtime']).resolve(strict=True)),runtime_inventory=record(rt),
            protocol=record(Path(spec['protocol']).resolve(strict=True)),selected_test_id=spec['test_id'],
            output_directory=str(Path(spec['output']).resolve()),memory_bytes=spec['memory_bytes'],wall_seconds=spec['wall_seconds'],
            slot_lock=str(directory/('native-'+str(ordinal)+'.lock')))
        write(path,ticket);reservation.attach_before_start(manifest['group_id'],case,path);paths[case]=path
    return paths
