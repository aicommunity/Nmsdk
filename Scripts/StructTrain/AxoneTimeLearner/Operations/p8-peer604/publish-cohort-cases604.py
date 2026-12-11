"""Wait for already running cases and publish only closed scientific children."""
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer604-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('cohort_publisher_support604',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
POLICY=support.read(OWN/'protocol.json')
support.need(POLICY['kind']=='axone_P8_cohort_case_publisher' and POLICY['stage']==604 and POLICY['node']=='AQUA3060' and
    POLICY['expected_cases']==4 and POLICY['maximum_wait_seconds']==122400 and
    POLICY['Native_allowed'] is POLICY['models_allowed'] is POLICY['new_claims_allowed'] is POLICY['new_tickets_allowed'] is False and
    POLICY['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=129600),'finite_model_free_publication_policy')
ctx=support.PeerControl(604,Path(__file__),POLICY,source_files=9)
def worker():
    value=dict(complete=False,finished=False,Native_executed=False,models_executed=False,new_claims_created=False,
        new_reservations_created=False,whole_TrainCal_semantics_read=False,full_P8_accepted=False)
    try:
        import p8_cohort_case_publication as publication
        own,binding,path=publication.initialize(ctx,support);root=publication.shared(ctx,support)
        q=POLICY['qualification'];directory=publication.D/'Reviews/p8-cohort602-publication-qualification-01'
        support.need(Path(q['directory'])==directory,'exact_qualification_location')
        actual=root/directory.relative_to(publication.D);proof=support.read(actual/'verification.json');owner=support.read(actual/'owner.json')
        support.need(support.record(actual/'verification.json')==q['proof'] and support.record(actual/'owner.json')==q['owner'] and
            proof['producer_root']==q['producer_root'] and proof['complete'] is True and proof['actual_checks']==29 and support.natural(owner),
            'actual_closed602_qualification')
        support.need(len(proof['critical_source_records'])==4 and all(support.record(OWN/name)==record for name,record in
            proof['critical_source_records'].items()),'same_actually_qualified_archive_transport_and_ownership_source')
        selected=[e for e in binding['cases'].values() if e['execution_node']==ctx.node]
        support.need(len(selected)==4,'exact_original_local_case_count')
        result=publication.watch_cases(ctx,support,binding)
        value.update(complete=result['complete'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            publications=result['publications'],failures=result['failures'],actual_cases=len(selected),
            seal_quantity_independent_TrainCal_Test_and_cold_import_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
