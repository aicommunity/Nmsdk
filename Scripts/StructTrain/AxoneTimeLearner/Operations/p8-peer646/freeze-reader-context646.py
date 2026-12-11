"""Freeze a separate25-module reader closure; no Native or old-context mutation."""
import ast
import importlib.util
import os
from pathlib import Path
import sys
import traceback
import unittest
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer646-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('context646_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_full_interleaved_reader_context646' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_reservations_allowed'] is False and P['module_count']==25 and P['test_methods']==55 and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800),'finite_source_only_context')
ctx=support.PeerControl(646,Path(__file__),P,source_files=22)
CONTEXT=support.C/'p8-reader646-context-frozen-01'


def need(value,reason):support.need(value,'context646_'+reason)


def worker():
    value=dict(complete=False,finished=False,models_executed=False,new_reservations_created=False,
        actual_M4_interleaved_Native_read=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        before_sdk=source_closure(support.SDK)
        baseline=support.C/'p8-reader607-context-frozen-01'
        need(support.record(baseline/'verification.json')==P['context607_proof'] and
            support.record(baseline/'owner.json')==P['context607_owner'] and
            support.read(baseline/'verification.json')['complete'] is True and
            support.natural(support.read(baseline/'owner.json')),'actual_closed_baseline607')
        old_records=support.read(baseline/'verification.json')['records']
        need(len(old_records)==19,'all_original_baseline_modules')
        for name,record in old_records.items():need(support.record(baseline/'modules'/name)==record,'every_original_baseline_byte')
        accepted=support.C/'p8-peer643-aqua3060-01';previous=support.C/'p8-peer643-source-01'
        need(support.record(accepted/'verification.json')==P['qualified643_proof'] and
            support.record(accepted/'owner.json')==P['qualified643_owner'] and
            support.read(accepted/'verification.json')['complete'] is True and
            support.read(accepted/'verification.json')['tests_run']==49 and support.natural(support.read(accepted/'owner.json')),
            'closed_full_positive_and_negative643_qualification')
        import p8_interleaved_reader_context as loader
        updated=('p8_scientific_parent_reading',*loader.EXTRA)
        source_rows={row['name']:row for row in own['files']}
        prior_rows={row['name']:row for row in support.read(previous/'source.json')['files']}
        for name in updated:
            leaf=name+'.py';need({k:source_rows[leaf][k] for k in ('bytes','sha256')}==
                {k:prior_rows[leaf][k] for k in ('bytes','sha256')},'same_seven_qualified_production_modules')
        CONTEXT.mkdir(exist_ok=False);modules=CONTEXT/'modules';modules.mkdir(exist_ok=False)
        records={};origins={}
        names=set(old_records)|{name+'.py' for name in loader.EXTRA}
        need(len(names)==25,'exact_new_module_set')
        for name in sorted(names):
            if name in {n+'.py' for n in updated}:
                origin=OWN/name;expected={k:source_rows[name][k] for k in ('bytes','sha256')}
                authority=dict(kind='current_Git_source',root_commit=own['root_commit'],workspace_path=source_rows[name]['workspace_path'])
            else:
                origin=baseline/'modules'/name;expected=old_records[name]
                authority=dict(kind='original_closed_frozen_context607',proof=P['context607_proof'])
            raw=origin.read_bytes();need(len(raw)<=512*1024 and support.record(origin)==expected,'exact_bounded_source_before_copy')
            ast.parse(raw)
            with (modules/name).open('xb') as stream:stream.write(raw)
            need(support.record(modules/name)==expected,'exact_frozen_copy')
            records[name]=expected;origins[name]=authority
        inventory=dict(kind='axone_P8_frozen_full_interleaved_reader_context',schema_version=1,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],source_files=25,records=records,origins=origins,
            original607_context_preserved=True,models_executed=False,new_reservations_created=False,
            actual_M4_interleaved_Native_read=False)
        support.save(CONTEXT/'module-inventory.json',inventory)
        complete=loader.load_reader_context(modules,records)
        need(callable(complete.read_parent),'actual_complete_reader_installed')
        controls=ctx.out/'context-controls';controls.mkdir(exist_ok=False)
        os.environ.update(AXONE_READER646_CONTEXT=str(CONTEXT),AXONE_READER646_CONTROLS=str(controls))
        sys.path.insert(0,str(OWN))
        suite=unittest.defaultTestLoader.loadTestsFromNames(['test_p8_interleaved_schedule_reading',
            'test_p8_interleaved_peer_reading','test_p8_interleaved_managed_journal','test_p8_interleaved_receipt_reading',
            'test_p8_interleaved_training_reading','test_p8_store_origin_contract','test_p8_interleaved_reader_context'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        need(result.testsRun==55 and result.wasSuccessful(),'all_frozen_context_and_semantic_controls')
        need({p.name for p in modules.iterdir()}==set(records) and all(support.record(modules/n)==r for n,r in records.items()),
            'whole_frozen_namespace_and_bytes_unchanged_after_tests')
        need(all(support.record(baseline/'modules'/n)==r for n,r in old_records.items()) and
            source_closure(support.SDK)==before_sdk,'original_context_and_SDK_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            source_files=25,tests_run=55,context_directory=str(CONTEXT),module_inventory=support.ref(CONTEXT/'module-inventory.json'),
            records=records,original607_preserved=True,actual_full_R2_scientific_acceptance=False)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())