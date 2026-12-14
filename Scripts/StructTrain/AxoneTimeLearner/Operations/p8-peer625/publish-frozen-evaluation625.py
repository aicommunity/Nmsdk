import importlib.util
from pathlib import Path
import sys
import traceback
sys.dont_write_bytecode=True
own=Path(r'C:\Projects\nmsdk-axone-control\p8-peer625-source-01')
sys.path.insert(0,str(own))
spec=importlib.util.spec_from_file_location('frozen_publisher_support625',own/'p8_peer_control_support.py')
support=importlib.util.module_from_spec(spec);sys.modules[spec.name]=support;spec.loader.exec_module(support)
policy=support.read(own/'protocol.json')
ctx=support.PeerControl(625,Path(__file__),policy,source_files=10)
def worker():
    result=dict(complete=False,finished=False,Native_executed=False,new_claims_created=False,new_reservations_created=False)
    try:
        descriptor,p=ctx.declaration()
        import p8_cohort_case_publication as common
        root=common.shared(ctx,support);q=p['qualification']
        directory=root/Path(q['directory']).relative_to(Path(r'E:\Nmsdk-AxoneTimeLearner-Data'))
        support.need(support.record(directory/'verification.json')==q['proof'] and support.record(directory/'owner.json')==q['owner'],'exact_closed_qualification')
        proof=support.read(directory/'verification.json')
        support.need(support.natural(support.read(directory/'owner.json')) and proof['complete'] is True and
            proof['producer_root']==q['producer_root'] and proof['Native_executed'] is proof['archive_published'] is False and
            len(proof['cases'])==1 and len(proof['cases'][0]['claim_faults_rejected'])==9,'actual_case_claim_qualification')
        actual={r['name']:support.record(ctx.own/r['name']) for r in descriptor['files'] if r['name'] not in (ctx.entry.name,'Register-AxoneOwnedPipeline.ps1')}
        support.need(actual==proof['critical_source_records'],'same_qualified_publication_code')
        import p8_frozen_evaluation_publication as publisher
        result.update(publisher.run(ctx,support))
    except Exception:result['error']=traceback.format_exc()
    result['finished']=True;support.save(ctx.out/'verification.json',result)
    return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())