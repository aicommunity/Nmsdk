"""Validate original cohort claims and closed-actor interfaces; no models."""
import copy
import importlib.util
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer602-source-01')
sys.path.insert(0,str(OWN))


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


support=load('P8_pub602_support',OWN/'p8_peer_control_support.py')
GIB=1024**3
POLICY=dict(kind='axone_P8_cohort_publication602_qualification',schema_version=1,node='AQUA3060',
    actual_startup_cases=10,claim_mutations=12,unpublished_local_cases=4,path_controls=2,actual_closed_Native_controls=1,
    complete_case_publication_attested=False,Native_allowed=False,models_allowed=False,
    new_claims_allowed=False,new_tickets_allowed=False,full_P8_accepted=False,
    limits=dict(memory_bytes=2*GIB,maximum_processes=16,maximum_wall_seconds=1800))
ctx=support.PeerControl(602,Path(__file__),POLICY,source_files=9)


def worker():
    state=dict(complete=False,finished=False,Native_executed=False,models_executed=False,
        new_claims_created=False,new_reservations_created=False,full_P8_accepted=False,
        complete_case_publication_attested=False,whole_TrainCal_semantics_read=False)
    try:
        import p8_cohort_case_archive as archive
        import p8_cohort_case_publication as publication
        own,binding,path=publication.initialize(ctx,support);root=support.C.parent
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');positive=[]
        for expected in binding['cases'].values():
            node=binding['nodes'][expected['execution_node']]
            snapshot=data/f"Reviews/p8-cohort{node['stage']}-startup-01/cases"/expected['attempt_id']
            first=archive.claim_scope(snapshot,expected,node)
            support.need(support.record(snapshot/'first-native-claim.json')==expected['frozen_records']['first-native-claim.json'],
                'same_original_first_claim_bytes')
            positive.append(expected['case_id'])
        sample=next(e for e in binding['cases'].values() if e['case_id']=='p8s_span25_r01_same_o7_hetero_teacher_plastic_seq')
        node=binding['nodes']['AQUA3060'];snapshot=data/'Reviews/p8-cohort600-startup-01/cases'/sample['attempt_id']
        first=support.read(snapshot/'first-native-claim.json');mutations=[]
        edits=[('pid',lambda v:v['original_coordinator']['identity'].__setitem__('pid',1)),
            ('creation',lambda v:v['original_coordinator']['current_kernel_identity'].__setitem__('creation_filetime','1')),
            ('membership',lambda v:v['original_coordinator'].__setitem__('actual_named_Job_membership',False)),
            ('gate',lambda v:v['original_gate_specification'].__setitem__('sha256','0'*64)),
            ('quantity',lambda v:v['capacity_admission']['ticket'].__setitem__('reserved_bytes',1)),
            ('physical',lambda v:v.__setitem__('physical_execution_sha256','0'*64)),
            ('aggregate',lambda v:v['aggregate_cohort_binding'].__setitem__('sha256','0'*64)),
            ('configuration',lambda v:v['exact_Git_configuration'].__setitem__('sha256','0'*64)),
            ('producer',lambda v:v.__setitem__('producer_root','0'*40)),
            ('node',lambda v:v.__setitem__('execution_node','MINIPC')),
            ('Test',lambda v:v.__setitem__('independent_Test_available_to_training',True)),
            ('schema',lambda v:v.__setitem__('schema_version',1))]
        for label,edit in edits:
            changed=copy.deepcopy(first);edit(changed)
            try:archive.claim_scope(snapshot,sample,node,changed)
            except ValueError:mutations.append(label)
            else:raise ValueError('publication602_mutated_claim_accepted_'+label)
        paths=[]
        for label,name in [('escape','../outside'),('absolute',str(data/'archive.root.json'))]:
            try:archive.member(snapshot,name)
            except ValueError:paths.append(label)
            else:raise ValueError('publication602_unsafe_member_accepted')
        actual=data/'NativeChecks/p8-traincal562-n15-span200-r01-cohost-01/native-gate/process'
        closed=archive.closed_actor(actual,dict(pid=17156,creation_filetime='134414366926078411',
            job='Local\\TimeLearner-13f27d9f-ba9c-4f00-9318-18f50daef0f8'),archive.NATIVE_LIMITS)
        support.need(closed['natural_success'] is closed['reported_peak_within_budget'] is True,'actual_independently_accepted562_Native')
        unpublished=[]
        for expected in binding['cases'].values():
            if expected['execution_node']!='AQUA3060':continue
            try:archive.terminal(expected['origin_primary'],binding_path=path)
            except (OSError,ValueError):unpublished.append(expected['case_id'])
            else:raise ValueError('publication602_unpublished_origin_accepted')
        support.need((len(positive),len(mutations),len(paths),len(unpublished))==(10,12,2,4),'all_declared_29_metadata_checks')
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],binding=support.ref(path),
            original_claims_checked=positive,claim_mutations_rejected=mutations,path_controls=paths,
            unpublished_origins_rejected=unpublished,actual_closed_Native=support.ref(actual/'result.json'),actual_checks=29,
            critical_source_records={name:support.record(OWN/name) for name in ('p8_cohort_case_archive.py','p8_cohort_case_publication.py',
                'p8_peer_closed_transport.py','p8_private_claim_ownership.py')},
            full_positive_or_negative_new_case_archive_still_requires_actual_closed_cohort_case=True)
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;support.save(ctx.out/'verification.json',state);return 0 if state['complete'] else 1


if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
