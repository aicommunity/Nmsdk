"""Read existing sealed672 archive after673 import refusal; no Native/copy/settlement replay."""
import copy
from contextlib import redirect_stdout
import importlib.util
import io
import json
import math
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer675-source-01';SDK=C.parent/'nmsdk-axone-sdks/p8-longwall516-01'
spec=importlib.util.spec_from_file_location('reader675_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_saved672_full_comparison675' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['compiler_allowed'] is P['new_claims_allowed'] is P['quantity_settlement_repeated'] is False and
    P['limits']==dict(memory_bytes=4*GIB,maximum_processes=16,maximum_wall_seconds=7200),'finite675_saved_data_only')
ctx=support.PeerControl(675,Path(__file__),P,source_files=8)
OUT=D/'Reviews/p8-fixed-header675-numerical-reading-01'
ATTEMPT='p8-fixed-numeric672-n15-span25-r01-01';PRIMARY=D/'Reviews'/ATTEMPT;ARCHIVE=D/'NativeChecks'/ATTEMPT
CONFIG='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/fixed-header-numerical-control-v1/n15-span25-r01-inputs.json'
ARCHIVE_ID='7d37d9df-beda-4bdd-9cc2-7068e364f154'
need,read,record=support.need,support.read,support.record


def worker():
    value=dict(complete=False,Native_executed=False,compiler_executed=False,new_claims_created=False,
               quantity_settlement_repeated=False,numerical_equivalence_for_one_window=False,
               scientific_dispatch_admitted=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        # Select the established historical reader SDK before any cached backend imports.
        sys.path.insert(0,str(SDK))
        from Scripts.StructTrain.TimeLearner import windows_process,native_gate
        need(Path(windows_process.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/windows_process.py').resolve() and
            Path(native_gate.__file__).resolve()==(SDK/'Scripts/StructTrain/TimeLearner/native_gate.py').resolve(),'actual_historical_reader_backend_before_context')
        for stage in (672,673):
            c=C/('p8-peer'+str(stage)+'-aqua3060-01')
            for name in ('verification.json','owner.json'):
                need((c/name).read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
                    'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed672673/'+str(stage)+'-'+name),'exact_closed_'+str(stage)+'_'+name)
        need(support.natural(read(C/'p8-peer672-aqua3060-01/owner.json')),'natural672_control_closure')
        failed=read(C/'p8-peer673-aqua3060-01/verification.json');closed=read(C/'p8-peer673-aqua3060-01/owner.json')
        need(failed['complete'] is False and failed['quantity_settled'] is True and
            'P8_runtime519_actual_new_gate_and_backend_modules' in failed['error'] and closed['returncode']==1 and
            closed['all_processes_closed'] is True and closed['descendants_terminated'] is False,'closed673_context_refusal_after_seal')
        entry=C/'p8-peer673-source-01/read-fixed-numerical673.py'
        need(entry.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer673/read-fixed-numerical673.py'),'exact_previous_reader')
        comparator_path=C/'p8-peer586-source-01/read-minipc-numerical586.py'
        need(comparator_path.read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],
            'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-peer586/read-minipc-numerical586.py'),'qualified_full_comparator586')
        comparator=support.load('reader675_qualified586',comparator_path)
        config=json.loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],CONFIG))
        need(config==read(ARCHIVE/'execution-context/configuration.json'),'exact_saved_configuration')
        prior=D/'Reviews/p8-fixed-header673-numerical-reading-01'
        inventory=read(prior/'original-primary-inventory.json')
        need((prior/'original-primary-inventory.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed672673/original-primary-inventory.json'),'original_inventory_retained_in_Git')
        need(all(record(PRIMARY/name)==record(ARCHIVE/name)==row for name,row in inventory.items()),'all_saved_original_and_archive_members')
        controls=read(prior/'archive-controls.json');need(controls['complete'] is True and len(controls['controls'])==6,'six_actual_archive_fault_controls')
        sealer=support.load('reader675_sealer',OWN/'Seal-Server15Attempt.py')
        args=dict(data_root=D,archive_id=ARCHIVE_ID,maximum_bytes=GIB,maximum_files=10000)
        pointer_path=D/'Seals'/ATTEMPT/'pointer.archive.json'
        with redirect_stdout(io.StringIO()):sealer.verify(SimpleNamespace(**args,verify_pointer=pointer_path))
        need(pointer_path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Docs/StructTrain/AxoneTimeLearner/Attempts/p8-closed672673/pointer.archive.json'),'existing_verified_pointer')
        settlement=read(prior/'quantity-settlement.json')
        need(settlement['complete'] is True and settlement['settlement']['exceeded_reservation'] is settlement['settlement']['over_capacity'] is False,'existing_quantity_settlement')
        value['quantity_already_settled']=True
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