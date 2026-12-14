"""Publish the two bound frozen Evaluations through the shared copy engine."""
from p8_peer_closed_transport import read
import p8_cohort_case_publication as copy_engine
import p8_frozen_evaluation_archive as archive

BINDING_WORKSPACE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/frozen-evaluation-bindings-v1/evaluation616619-bindings.json'


def run(ctx,support):
    own,p=ctx.declaration()
    support.need(p['kind']=='axone_P8_frozen_Evaluation_case_publisher' and p['schema_version']==1 and
        p['node']==ctx.node and p['node'] in ('AQUA3060','MINIPC') and p['binding_workspace']==BINDING_WORKSPACE and
        p['Native_allowed'] is p['models_allowed'] is p['new_claims_allowed'] is p['new_tickets_allowed'] is False and
        p['limits']['memory_bytes']==2*1024**3 and p['limits']['maximum_processes']==16 and
        0<p['maximum_wait_seconds']<p['limits']['maximum_wall_seconds']<=604800,'finite_frozen_publisher_policy')
    raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],BINDING_WORKSPACE)
    path=ctx.own/'frozen-evaluation-bindings.json'
    if path.exists():support.need(path.read_bytes()==raw,'same_existing_frozen_binding')
    else:
        with path.open('xb') as stream:stream.write(raw)
    binding=archive.bindings(path)
    result=copy_engine.watch_cases(ctx,support,binding,contract=archive,binding_filename=path.name)
    return dict(result,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
        Native_executed=False,new_claims_created=False,new_reservations_created=False,
        scientific_Evaluation_data_read=False,full_P8_accepted=False)
