"""Tie diagnostic selections to both original Jobs even after an unsuccessful run."""
from p8_sealed_window_diagnostic import need,read_json
from p8_peer_closed_transport import closed_actor
import p8_cohort_case_archive as cohort
import p8_activity_case_archive as activity


def closed_run(a,mode,node,activity_pin=None):
    need(node in ('MINIPC','AQUA3060') and a.status['execution_node']==node,'node')
    if mode=='teacher':
        name='cohort-binding.json'
        a.raw(name)
        expected=cohort.bindings(a.root/name)['cases'][a.root.name]
        need(expected['execution_node']==node,'teacher_node')
        kind='axone_P8_local_cohort_case'
    else:
        need(mode=='activity' and activity_pin is not None,'pinned_activity')
        name='activity-binding.json'
        a.raw(name)
        binding=activity.bindings(a.root/name,trusted_record=activity_pin,execution_node=node)
        expected,=[r for r in binding['cases'] if r['attempt_id']==a.root.name]
        kind='axone_P8_activity_case'
    admission=expected['admission']
    record=admission['runtime_case']
    a.raw('inputs/runtime-case.json')
    need(a.used['inputs/runtime-case.json']=={k:record[k] for k in ('bytes','sha256')},'original_configuration')
    doc=read_json(a.raw('result.json'))
    identity=doc
    if mode=='activity' and node=='AQUA3060':
        identity=read_json(a.raw('first-native-claim.json'))
        wrapper=read_json(a.raw('wrapper-result.json'))
        need(wrapper['attempt_id']==a.root.name and wrapper['case_id']==admission['case_id'] and
             wrapper['actual_dispatch_performed'] is True and wrapper['finished'] is True and
             all(wrapper['result_record'][k]==a.used['result.json'][k] for k in ('bytes','sha256')) and
             read_json(a.raw('accepted-admission.json'))==admission and
             identity['kind']=='axone_P8_activity_TrainCal_first_physical_claim' and
             all(doc.get(k,identity[k])==identity[k] for k in ('case_id','attempt_id','physical_execution_sha256')),
             'actual_activity_claim_and_wrapper')
    need(doc['kind']==kind and doc['finished'] is True and doc['first_claim_consumed'] is True and
         identity['attempt_id']==a.root.name==admission['attempt_id'] and identity['case_id']==admission['case_id'] and
         identity['physical_execution_sha256']==admission['physical_execution_sha256'] and
         doc['independent_Test_executed'] is doc['full_P8_accepted'] is False,'closed_scope')
    out={}
    for role,folder,limits in [('owner','owned-job',cohort.OWNER_LIMITS),('native','native-gate/process',cohort.NATIVE_LIMITS)]:
        for n in ('owned-process','request','limits-before-exec','limits-after','result'):
            a.raw(folder+'/'+n+'.json')
        actor=cohort.actor_expected(expected[role+'_identity'])
        receipt=closed_actor(a.root/folder,actor,limits)
        r=receipt['result']
        need(r==(doc['native_process'] if role=='native' else read_json(a.raw('owner.json'))),'same_'+role)
        out[role]=dict(**actor,exit_filetime=r['process_times']['exit_filetime'],execution=r['execution'],
                       returncode=r['returncode'],wall_seconds=r['wall_seconds'],validity=r['validity'],
                       descendants_terminated=r['descendants_terminated'],natural=receipt['natural_success'],
                       peak_within_budget=receipt['reported_peak_within_budget'])
    need(int(out['owner']['creation_filetime'])<=int(out['native']['creation_filetime'])<
         int(out['native']['exit_filetime'])<=int(out['owner']['exit_filetime']),'nested_lifetimes')
    a.verify_after()
    return dict(attempt=a.root.name,execution_node=node,actors=out,producer_complete=doc['complete'],
                process_closure_verified=True,scientific_acceptance=False,automatic_retry=False)

