"""Bounded numeric journal fixtures in the exact independent-reader context."""
import importlib.util
from pathlib import Path
import sys
import traceback
import unittest
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer641-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('receipt641_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_interleaved_receipt641_qualification' and P['node']=='AQUA3060' and
    P['Native_allowed'] is P['new_reservations_allowed'] is False and P['test_methods']==42 and
    P['limits']==dict(memory_bytes=2*1024**3,maximum_processes=16,maximum_wall_seconds=1800),'finite_fixture_scope')
ctx=support.PeerControl(641,Path(__file__),P,source_files=16)


def worker():
    value=dict(complete=False,finished=False,models_executed=False,new_reservations_created=False,scientific_TrainCal_accepted=False)
    try:
        own,_=ctx.declaration()
        import p8_cohort_independent_reading as common
        context=support.C/'p8-reader607-context-frozen-01'
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and
            support.read(context/'verification.json')['complete'] is True and support.natural(support.read(context/'owner.json')),
            'actual_closed_frozen_context607')
        common.load_reader_context(context/'modules',support.read(context/'verification.json')['records'])
        support.load('p8_scientific_parent_reading',OWN/'p8_scientific_parent_reading.py')
        sys.path.insert(0,str(OWN))
        suite=unittest.defaultTestLoader.loadTestsFromNames(['test_p8_interleaved_schedule_reading',
            'test_p8_interleaved_peer_reading','test_p8_interleaved_managed_journal','test_p8_interleaved_receipt_reading'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        support.need(result.testsRun==42,'every_declared_test_executed')
        value.update(complete=result.wasSuccessful(),producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),synthetic_fixtures_only=True,
            actual_M4_interleaved_Native_read=False,private_receipt_content_read=False,synthetic_receipt_content_tested=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())