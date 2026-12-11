"""Wait for exact672 closure, retain/seal/account archive and compare all first-window bits."""
import copy
from contextlib import redirect_stdout
import ctypes
import importlib.util
import io
import json
import math
from pathlib import Path
import shutil
import sys
import time
import traceback
from types import SimpleNamespace
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer673-source-01';SDK=C.parent/'nmsdk-axone-sdks/686dbaf1'
spec=importlib.util.spec_from_file_location('reader673_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB,MIB=1024**3,1024**2
support.need(P['kind']=='axone_P8_fixed_header673_full_numerical_reader' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['new_claims_allowed'] is False and P['maximum_wait_seconds']==5400 and
    P['limits']==dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=14400),'finite673_read_archive_compare')
ctx=support.PeerControl(673,Path(__file__),P,source_files=9)
OUT=D/'Reviews/p8-fixed-header673-numerical-reading-01'
ATTEMPT='p8-fixed-numeric672-n15-span25-r01-01';PRIMARY=D/'Reviews'/ATTEMPT;ARCHIVE=D/'NativeChecks'/ATTEMPT
DIRECTORY=C/'p8-peer672-aqua3060-01'
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/fixed-header-numerical-control-v1/n15-span25-r01-inputs.json'
ARCHIVE_ID='7d37d9df-beda-4bdd-9cc2-7068e364f154'
need,read,record=support.need,support.read,support.record


def wait_closed():
    from Scripts.StructTrain.TimeLearner.windows_process import _Windows
    api=_Windows();kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    opening=kernel.OpenProcess;opening.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];opening.restype=ctypes.c_void_p
    deadline=time.monotonic()+5400;observations=[];last=-60.;missing_since=None
    while not (DIRECTORY/'owner.json').exists():
        now=time.monotonic();need(now<deadline,'wait_exhausted_no_replay_authority')
        handle=opening(0x1000|0x100000,False,16156)
        if handle:
            try:
                identity=api.identity(handle);running=api.running(handle)
                need(identity['creation_filetime']=='134415012294948669' and Path(identity['executable'])==Path(sys.executable),'exact_original672_wait_identity')
                if now-last>=30:observations.append(dict(identity=identity,running=running,observed_monotonic=now));last=now
                if running:missing_since=None
                elif missing_since is None:missing_since=now
            finally:api.close(handle)
        elif missing_since is None:missing_since=now
        if missing_since is not None:need(now-missing_since<30,'original_worker_missing_without_closed_receipt_no_replay_authority')
        time.sleep(2)
    support.save(OUT/'wait-observations.json',dict(complete=True,observations=observations,Native_replayed=False))
    owner=read(DIRECTORY/'owner.json');proof=read(DIRECTORY/'verification.json')
    need(support.natural(owner) and proof['complete'] is True and owner==read(DIRECTORY/'owned-job/result.json'),'closed_success672')
    return proof


def copy_exact(source,target):
    source=Path(source);target=Path(target)
    need(not source.is_symlink() and not source.is_junction(),'regular_copy_source')
    expected=record(source);target.parent.mkdir(parents=True,exist_ok=True)
    need(not target.exists(),'new_archive_member');shutil.copyfile(source,target)
    need(record(source)==record(target)==expected,'copied_bytes_exact');return expected


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,new_claims_created=False,
               numerical_equivalence_for_one_window=False,scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False);sys.path.insert(0,str(SDK))
        comparator_path=C/'p8-peer586-source-01/read-minipc-numerical586.py'
        need(comparator_path.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer586/read-minipc-numerical586.py'),'qualified_full_comparator586')
        comparator=support.load('reader673_qualified586',comparator_path)
        source_path=C/'p8-peer672-source-01/source.json'
        need(source_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-numeric672-startup/source.json'),'exact_original_source_descriptor')
        source=read(source_path)
        need(source['root_commit']=='8dc6f56843b4e85e037d7a012ec42aceb388338d' and len(source['files'])==5,'original672_source')
        for row in source['files']:
            path=C/'p8-peer672-source-01'/row['name'];need(path.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']),'every672_source_git_blob')
        config_raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG);config=json.loads(config_raw)
        need(config_raw==(D/'Reviews/p8-fixed-header671-numerical-admission-01/numeric-control-inputs.json').read_bytes(),'exact_published671_config')
        proof=wait_closed();need(proof==read(PRIMARY/'verification.json'),'same_original672_final_proof')
        need(not ARCHIVE.exists(),'fresh_archive_no_replay')
        ARCHIVE.mkdir();inventory={};total=0
        for path in sorted(PRIMARY.rglob('*')):
            need(not path.is_symlink() and not path.is_junction(),'primary_reparse')
            if not path.is_file():continue
            rel=path.relative_to(PRIMARY);total+=path.stat().st_size
            need(total<=512*MIB and len(inventory)<10000,'bounded_whole_primary')
            inventory[rel.as_posix()]=copy_exact(path,ARCHIVE/rel)
        for path in sorted((DIRECTORY/'owned-job').rglob('*')):
            if path.is_file():copy_exact(path,ARCHIVE/'controller'/path.relative_to(DIRECTORY/'owned-job'))
        context=ARCHIVE/'execution-context';context.mkdir()
        for name in [row['name'] for row in source['files']]+['source.json','protocol.json','source-packet-verification.json']:
            copy_exact(C/'p8-peer672-source-01'/name,context/name)
        (context/'configuration.json').write_bytes(config_raw)
        manifest=read(config['control_runtime_manifest']['path']);copy_exact(config['control_runtime_manifest']['path'],context/'runtime.json')
        for row in [manifest['executable'],manifest['app_ini'],*manifest['resolved_libraries'],*manifest['runtime_auxiliary_files'].values()]:
            copy_exact(row['path'],ARCHIVE/'runtime'/Path(row['path']).name)
        support.save(OUT/'original-primary-inventory.json',inventory)
        support.save(ARCHIVE/'result.json',dict(kind='axone_P8_fixed_header_numerical_case',schema_version=1,execution_node='AQUA3060',
            attempt_id=ATTEMPT,origin=str(PRIMARY),archival_producer_root=own['root_commit'],original_producer_root=proof['producer_root'],
            original_primary_inventory=support.ref(OUT/'original-primary-inventory.json'),numerical_equivalence_attested=False))
        contract=support.load('reader673_contract',OWN/'p8_fixed_numerical_archive.py');status=contract.terminal(ARCHIVE)
        original_read=contract.read;controls=[]
        faults=[('fake_Train','verification.json',lambda d:d.update(Train_executed=True)),
            ('wrong_origin','result.json',lambda d:d.update(origin='E:/wrong')),
            ('wrong_native_identity','native-gate/process/owned-process.json',lambda d:d.update(creation_filetime='0')),
            ('wrong_native_budget','native-gate/process/request.json',lambda d:d.update(memory_bytes=4*GIB)),
            ('wrong_claim','first-native-claim.json',lambda d:d.update(physical_execution_sha256='0'*64)),
            ('wrong_source','execution-context/source.json',lambda d:d.update(root_commit='0'*40))]
        for name,relative,change in faults:
            def faulty(path,relative=relative,change=change):
                document=original_read(path)
                if Path(path)==ARCHIVE/relative:change(document)
                return document
            contract.read=faulty
            try:
                try:contract.terminal(ARCHIVE)
                except ValueError:controls.append(name)
                else:raise RuntimeError('archive fault accepted: '+name)
            finally:contract.read=original_read
        need(len(controls)==6,'all_six_actual_archive_fault_controls_rejected')
        support.save(OUT/'archive-controls.json',dict(complete=True,controls=controls,actual_archive_modified=False))
        sealer=support.load('reader673_sealer',OWN/'Seal-Server15Attempt.py')
        args=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=GIB,maximum_files=10000)
        pointer_path=D/'Seals'/ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):
            sealer.seal(SimpleNamespace(**args,attempt=ARCHIVE,role='native',seal_id=ATTEMPT))
            sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        pool=DiskCapacity(C/'bound-runtime-control-primary-capacity-v1');ticket=read(PRIMARY/'first-native-claim.json')['capacity_admission']['ticket']
        pointer=read(pointer_path);settlement=pool.commit_closed(ticket['token'],pointer['total_bytes'],pointer)
        need(settlement['exceeded_reservation'] is settlement['over_capacity'] is False,'closed_quantity_inside_reservation')
        support.save(OUT/'quantity-settlement.json',dict(complete=True,pointer=support.ref(pointer_path),settlement=settlement));value['quantity_settled']=True
        prefix,module,evaluation,saved,provenance=comparator.original_context()
        root=ARCHIVE/'native-gate/native/P8PeerNumericalControl';store=ARCHIVE/'native-gate/native/P8PeerNumericalControlStore'
        study=module.Study(root);summary=study.summary
        need(summary['kind']=='axone_p8_single_window_peer_numerical_control' and summary['complete'] is True and summary['captured_windows']==1 and
            summary['samples']==30001 and summary['dense_scalars']==450015 and summary['frequency_hz']==20000 and
            summary['full_packet_requests']==3 and summary['full_packet_windows']==266 and
            all(summary[k] is False for k in ('full_packet_consumed','Train_executed','Cal_executed','threshold_selected','independent_Test_program_completed','numerical_equivalence_attested','scientific_P8_complete')),'single_window_not_full_Test')
        freeze=read(config['original_inputs'][1]['path'])
        need(study.json('input-freeze.json')==freeze and study.json('input-export-manifest.json')==read(config['original_inputs'][0]['path']),'actual_original_export_and_freeze')
        entry=study.json('IndependentTest_0.json');stream=module.EvaluationStream(evaluation,freeze)
        reading=stream.consume(root,store,entry)
        need(reading['samples']==30001 and reading['scalars']==450015 and stream.count==1,'full_window_physics_read')
        phase=study.json('phase0-control-report.json');need(phase['complete'] is phase['finished'] is False and phase['state']=='Ready' and len(phase['journal'])==1,'intentional_whole_Test_boundary')
        report=study.json('observation-store.json');need(report['stored_windows']==1 and report['faulted'] is False and Path(report['root'])==PRIMARY/'native-gate/native/P8PeerNumericalControlStore','explicit_store_origin')
        original_entry=prefix.closed_json(saved['closed_window']['path']);original_root=Path(saved['closed_window']['path']).parent
        dense=comparator.compare_dense(original_root,original_entry['traces']['dense'],root,entry['traces']['dense'])
        from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values
        original_packet=values(original_root.parent/'P8ScientificEvaluationStore',original_entry['window_reference']);current_packet=values(store,entry['window_reference'])
        original_bits,current_bits=comparator.full_bits(original_packet),comparator.full_bits(current_packet)
        differences=comparator.packet_differences(original_packet,current_packet)
        changed=copy.deepcopy(current_packet);frame=changed[1]['native']['samples'][0];old=float(frame['lt_potential']);frame['lt_potential']=math.nextafter(old,math.inf)
        need(math.isfinite(frame['lt_potential']) and comparator.full_bits(changed)['sha256']!=current_bits['sha256'],'one_ULP_fault_detected')
        equivalent=dense['differing_scalars']==0 and original_bits==current_bits and not differences
        support.save(OUT/'numerical-comparison.json',dict(complete=True,dense=dense,current_window_reading=reading,
            original_accepted526_window_reading=saved['reading'],native_and_full_physical_original=original_bits,native_and_full_physical_current=current_bits,
            first_packet_differences=differences,actual_one_ULP_fault_detected=True,study_byte_inventory=study.remaining_bytes(),
            numerical_equivalence_for_one_window=equivalent,scope='span25_R01_M4_20kHz_first_target_only',
            potentials_in_arbitrary_model_units=True,epsilon_used=False,scientific_dispatch_admitted=False,full_P8_accepted=False))
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        need(all(record(PRIMARY/name)==row for name,row in inventory.items()),'original_primary_unchanged_after_reading')
        value.update(complete=True,producer_root=own['root_commit'],numerical_equivalence_for_one_window=equivalent,
            dense_scalars_compared=450015,all_native_frames_and_frozen_physical_images_compared=True,
            numerical_comparison=support.ref(OUT/'numerical-comparison.json'),archive_pointer=support.ref(pointer_path),
            original_baseline_recalculated=False,remaining_P8_conditions_still_require_their_own_admissions=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())