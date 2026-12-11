"""Full shared Cal/export regression on two already accepted physical archives."""
import importlib.util
from pathlib import Path
import shutil
import sys
import traceback
import unittest
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer643-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('parent643_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_interleaved_full_reader643_qualification' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_reservations_allowed'] is False and P['test_methods']==49 and P['spans_ms']==[50] and
    P['limits']==dict(memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=3600),'finite_retained_reader_scope')
ctx=support.PeerControl(643,Path(__file__),P,source_files=20)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
REGRESSION=D/'Reviews/p8-shared-Cal643-regression-01'


def need(value,reason):support.need(value,'parent643_'+reason)


def worker():
    value=dict(complete=False,finished=False,models_executed=False,new_reservations_created=False,
        actual_M4_interleaved_Native_read=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        failed=support.C/'p8-peer642-aqua3060-01';old=support.read(failed/'verification.json');closed=support.read(failed/'owner.json')
        need(old['complete'] is False and old['models_executed'] is old['new_reservations_created'] is False and
            'p8_peer_store_relocation_explicit_original_root' in old['error'] and closed['returncode']==1 and
            closed['all_processes_closed'] is True and closed['descendants_terminated'] is False and
            closed['process_times']['creation_filetime']=='134414907580906759' and
            closed['process_times']['exit_filetime']=='134414910551793861','closed642_preserved_type_failure')
        original200=Path(P['accepted200_reading'])
        need(support.record(original200)==dict(bytes=4327,sha256='707a53be789ec846302f1cde0a83c706607894a42e4a0cb9c899bae8bd1554da') and
            support.read(failed/'retained-200-regression.json')==support.read(original200),'actual_full200_comparison_reused_without_reprocessing')
        value['previous_full200_regression_reused']=True
        import p8_cohort_independent_reading as common
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before_sdk=source_closure(support.SDK)
        context=support.C/'p8-reader607-context-frozen-01'
        need(support.record(context/'verification.json')==P['context_proof'] and support.record(context/'owner.json')==P['context_owner'] and
            support.read(context/'verification.json')['complete'] is True and support.natural(support.read(context/'owner.json')),'actual_closed_context607')
        common.load_reader_context(context/'modules',support.read(context/'verification.json')['records'])
        parent=support.load('p8_scientific_parent_reading',OWN/'p8_scientific_parent_reading.py')
        sys.path.insert(0,str(OWN))
        import p8_interleaved_parent_reading as interleaved
        suite=unittest.defaultTestLoader.loadTestsFromNames(['test_p8_interleaved_schedule_reading',
            'test_p8_interleaved_peer_reading','test_p8_interleaved_managed_journal','test_p8_interleaved_receipt_reading',
            'test_p8_interleaved_training_reading','test_p8_store_origin_contract'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        need(result.testsRun==49 and result.wasSuccessful(),'all_declared_components')
        support.save(ctx.out/'component-tests.json',dict(complete=True,tests_run=result.testsRun,
            failures=len(result.failures),errors=len(result.errors),synthetic_fixtures_only=True,Native_executed=False))
        need(shutil.disk_usage(D).free>=64*1024**3,'actual_primary_disk_headroom')
        REGRESSION.mkdir(exist_ok=False);outcomes=[]
        for definition in P['cases']:
            span=definition['span_ms'];accepted=Path(definition['accepted_directory'])
            need(support.record(accepted/'verification.json')==definition['proof'] and
                support.record(accepted/'independent-whole-TrainCal-reading.json')==definition['reading'] and
                support.read(accepted/'verification.json')['complete'] is True and
                support.read(accepted/'verification.json')['whole_TrainCal_semantics_read'] is True and
                support.natural(support.read(accepted/'owner.json')),'actual_accepted_'+str(span))
            primary=D/'NativeChecks'/definition['attempt_id'];condition=support.read(primary/'inputs/runtime-case.json')
            output=REGRESSION/str(span);output.mkdir(exist_ok=False)
            protected={str(path):support.record(path) for path in
                (accepted/'verification.json',accepted/'independent-whole-TrainCal-reading.json',primary/'inputs/runtime-case.json')}
            # Both explicit readers must reject the opposite declared schedule
            # before scientific processing. No source condition is relabelled.
            try:interleaved.read_parent(primary/'native-gate/native/P8ScientificTrainCal',condition,output)
            except ValueError as error:need('explicit_complete_managed_interleaved_reader' in str(error),'opposite_scope_error')
            else:raise ValueError('sequential_parent_admitted_as_interleaved')
            support.save(ctx.out/('reading-'+str(span)+'-started.json'),dict(complete=False,span_ms=span,Native_replayed=False))
            kwargs={} if definition['original_store_root'] is None else dict(original_store_root=definition['original_store_root'])
            reading=parent.read_parent(primary/'native-gate/native/P8ScientificTrainCal',condition,output,**kwargs)
            previous=support.read(accepted/'independent-whole-TrainCal-reading.json')
            need(reading==previous,'entire_retained_semantic_result_equal_'+str(span))
            need(all(support.record(path)==record for path,record in protected.items()),'accepted_metadata_unchanged')
            record=support.save(ctx.out/('retained-'+str(span)+'-regression.json'),reading)
            outcomes.append(dict(span_ms=span,complete=True,whole_original_TrainCal_read=True,
                training_windows=reading['training']['windows'],Cal_dense_scalars=reading['Cal_dense_scalars'],
                original_semantic_result_equal=True,reading=record,Native_replayed=False))
        need(source_closure(support.SDK)==before_sdk,'original_SDK_unchanged')
        need(sum(p.stat().st_size for p in REGRESSION.rglob('*') if p.is_file())<=256*1024**2,'bounded_projection_output')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],tests_run=49,
            actual_retained_full_regressions=outcomes,positive_and_negative_outcomes_preserved=True,
            new_interleaved_full_native_path_attested=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())