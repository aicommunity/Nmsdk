"""Contained server-only full reader; no Native or training authority."""
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer630-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('cohort_reader630_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
POLICY=support.read(OWN/'protocol.json')
support.need(POLICY['kind']=='axone_P8_full_cohort_reader630' and POLICY['node']=='AQUA3060' and
    POLICY['allowed_publication_roots']==['69e8ad0392e23123fec31e4d166dd7ef977ecd3b'] and
    POLICY['Native_allowed'] is POLICY['new_claims_allowed'] is POLICY['new_tickets_allowed'] is False and
    POLICY['limits']==dict(memory_bytes=2147483648,maximum_processes=16,maximum_wall_seconds=172800) and
    POLICY['maximum_wait_seconds']==129600,'bounded_model_free_reader_protocol')
ctx=support.PeerControl(630,Path(__file__),POLICY,source_files=8)


def worker():
    value=dict(complete=False,finished=False,models_executed=False,new_reservations_created=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        repair=POLICY['reader_repair628'];repair_dir=Path(repair['directory'])
        support.need(support.record(repair_dir/'verification.json')==repair['proof'] and
            support.record(repair_dir/'owner.json')==repair['owner'] and support.natural(support.read(repair_dir/'owner.json')) and
            support.read(repair_dir/'verification.json')['complete'] is True and
            support.read(repair_dir/'verification.json')['Native_stopped'] is False,'closed_exact_idle_reader_repair628')
        import p8_cohort_independent_reading as reader
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        context=support.C/'p8-reader607-context-frozen-01'
        proof=support.read(context/'verification.json');closed=support.read(context/'owner.json')
        support.need(support.record(context/'verification.json')==POLICY['context_proof'] and
            support.record(context/'owner.json')==POLICY['context_owner'] and proof['complete'] is True and
            proof['source_files']==19 and support.natural(closed),'actual_closed_frozen_context607')
        parent=reader.load_reader_context(context/'modules',proof['records'])
        sealer=support.load('cohort_reader630_sealer',OWN/'Seal-Server15Attempt.py')
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        output=data/'Reviews/p8-full-cohort630-reading-01';output.mkdir(exist_ok=False)
        pool=DiskCapacity(support.C/'p8-local-ten596-capacity-v1')
        result=reader.read_published_cases(data_root=data,output=output,
            binding_path=support.C/'p8-peer604-source-01/cohort600601-bindings.json',
            sealer=sealer,pool=pool,parent_reader=parent,maximum_wait_seconds=129600)
        value.update(complete=result['complete'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            reading_result=result,scientific_output=str(output),independent_Test_and_cold_import_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value);return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
