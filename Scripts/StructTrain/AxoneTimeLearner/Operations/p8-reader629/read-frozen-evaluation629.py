"""Contained full-reader service for the two started frozen Evaluations."""
import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer629-source-01')
sys.path.insert(0,str(OWN))
spec=importlib.util.spec_from_file_location('frozen_reader629_support',OWN/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_full_frozen_Evaluation_reader629' and P['node']=='AQUA3060' and
    P['spans_ms']==[50,100] and P['allowed_publication_roots']==['b2a56c1744ae7ef7379d1c3096dc7c8794eb9f88'] and
    P['Native_allowed'] is P['new_claims_allowed'] is P['new_tickets_allowed'] is False and
    P['maximum_wait_seconds']==172800 and P['limits']==dict(memory_bytes=4*1024**3,maximum_processes=16,maximum_wall_seconds=216000),
    'bounded_full_frozen_reader629')
ctx=support.PeerControl(629,Path(__file__),P,source_files=14)
BINDING='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen-evaluation-bindings-v1/evaluation616619-bindings.json'


def worker():
    value=dict(complete=False,finished=False,models_executed=False,new_reservations_created=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration()
        repair=P['reader_repair628'];repair_dir=Path(repair['directory'])
        support.need(support.record(repair_dir/'verification.json')==repair['proof'] and
            support.record(repair_dir/'owner.json')==repair['owner'] and support.natural(support.read(repair_dir/'owner.json')) and
            support.read(repair_dir/'verification.json')['complete'] is True and
            support.read(repair_dir/'verification.json')['Native_stopped'] is False,'closed_exact_idle_reader_repair628')
        import p8_cohort_independent_reading as context_reader
        from Scripts.StructTrain.AxoneTimeLearner.main_capacity import DiskCapacity
        context=support.C/'p8-reader607-context-frozen-01'
        proof=support.read(context/'verification.json');closed=support.read(context/'owner.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            proof['source_files']==19 and support.natural(closed),'original_closed_frozen_context607')
        context_reader.load_reader_context(context/'modules',proof['records'])
        evaluation=support.load('p8_scientific_evaluation_reading',OWN/'p8_scientific_evaluation_reading.py')
        sealer=support.load('frozen_reader629_sealer',OWN/'Seal-Server15Attempt.py')
        sys.path.insert(0,str(OWN))
        import p8_frozen_evaluation_reading as reader
        import p8_frozen_evaluation_archive as archive
        raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BINDING)
        binding_path=OWN/'frozen-evaluation-bindings.json'
        with binding_path.open('xb') as stream:stream.write(raw)
        archive.bindings(binding_path)
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        output=data/'Reviews/p8-full-frozen-evaluation629-reading-01';output.mkdir(exist_ok=False)
        cache={}
        def input_bytes(path):
            if path not in cache:cache[path]=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],path)
            return cache[path]
        result=reader.read_published_cases(data_root=data,output=output,binding_path=binding_path,sealer=sealer,
            pool=DiskCapacity(support.C/'p8-frozen-evaluation613-capacity-v1'),evaluation_reader=evaluation,input_bytes=input_bytes,
            maximum_wait_seconds=172800)
        value.update(complete=result['complete'],producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            reading_result=result,scientific_output=str(output),remaining_P8_conditions_still_required=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    return 0 if value['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
