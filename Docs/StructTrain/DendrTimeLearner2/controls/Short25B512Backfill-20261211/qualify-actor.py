import sys,json,hashlib,inspect,importlib.util
from copy import deepcopy
from pathlib import Path
sys.dont_write_bytecode=True
home=Path('C:/Users/User/.codex/worktrees/dendr-timelearner2');repo=home/'nmsdk'
sys.path.insert(0,str(repo))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.external_archive import store
from Scripts.StructTrain.TimeLearner.dendr_case_replication import replicate_case
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
work=home/'management/short25-b512-backfill-20261211-a1';prep=load(work/'preparation.json')
ctx=contexts(load(home/'management/matrix-manager-20261211-a5/storage.json'));root=ctx['primary'].checked()
job=prep['job_id'];q=load(root/'incoming'/job/'request.json');expected=prep['B512_resource_admission']
actor_path=home/'management/short25-b512-addressed-actor-20261211.py'
spec=importlib.util.spec_from_file_location('B512_addressed_actor_qualification',actor_path)
actor=importlib.util.module_from_spec(spec);spec.loader.exec_module(actor)
positive=actor.addressed_resources(q,'Worker4',expected);require(positive['memory']==10*actor.GIB,'B512_actor_positive_limits')
checks=[dict(case='exact_B512_profile',accepted=True)]
for name,field,value in [('other_condition','condition_id','dtl2_classic_span25_c1000pf_ns_canonical_b128_b'),
    ('other_host','worker_host','Elder'),('generic_schema','schema_version',4),
    ('frequency_control','kind','dendr_timelearner2_condition_frequency_control'),
    ('technical_retry','technical_retry',True)]:
    bad=deepcopy(q);bad[field]=value
    try:actor.addressed_resources(bad,'Worker4',expected)
    except AssertionError:checks.append(dict(case=name,rejected=True))
    else:raise AssertionError(name)
bad=deepcopy(q);bad['short_bridge_admission']['worker_memory_bytes']=9*actor.GIB
try:actor.addressed_resources(bad,'Worker4',expected)
except AssertionError:checks.append(dict(case='reduced_resource_claim',rejected=True))
else:raise AssertionError('reduced_resource_claim')
source_files=['dendr_retire_case.py','dendr_remote_campaign.py']
source='\n'.join((repo/'Scripts/StructTrain/TimeLearner'/name).read_text(encoding='utf8') for name in source_files)
source+='\nGIB=1024**3\nCONDITION='+repr(actor.CONDITION)+'\nEXPECTED_ADMISSION='+repr(expected)+'\nEXPECTED_REQUEST='+repr(q)+'\n'
source+=inspect.getsource(actor.addressed_resources)
source+='''
_original_phase_resources=phase_resources
def phase_resources(q,host):
    if q['schema_version']==3:return addressed_resources(q,host,EXPECTED_ADMISSION)
    return _original_phase_resources(q,host)
def addressed_execute(payload):
    assert payload['worker_host']=='Worker4' and payload['job_id']==EXPECTED_REQUEST['job_id']
    if payload['action']=='start':
        observed=execute(dict(payload,action='resources'))
        need=addressed_resources(EXPECTED_REQUEST,'Worker4',EXPECTED_ADMISSION)
        if observed['actual_available_memory']<need['memory']+GIB+256*1024**2:
            return dict(state='deferred_resources',operation='addressed_B512_bootstrap_memory_margin',
                required_memory=need['memory']+GIB+256*1024**2,observed=observed,scientific_operations_submitted=0)
    return execute(payload)
'''
compile(source,'addressed-B512-remote','exec')
path=work/'addressed-remote.py'
with path.open('x',encoding='utf8',newline='\n') as stream:stream.write(source)
proof=dict(kind='dendr_timelearner2_short25_B512_addressed_actor_qualification',schema_version=1,
    execution='completed',validity='valid',condition_id=actor.CONDITION,job_id=job,
    resource_contracts=checks,total_resource_contracts=len(checks),
    remote_source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    actor_source_sha256=hashlib.sha256(actor_path.read_bytes()).hexdigest(),
    ordinary_profile_unchanged=True,additional_bootstrap_margin_bytes=256*1024**2,
    immutable_SDKs_edited=False,scientific_operations_submitted=0,
    launch_requires_clean_published_source_matching_every_packet_Python_file=True,
    existing_scientific_intent_forces_observation_instead_of_launch=True)
write_json_record(work/'actor-qualification.json',proof,output_root=work)
pub=root/'runs'/job
for path,label in [(actor_path,'actor-source.py'),(path,'addressed-remote-source.py'),
    (work/'actor-qualification.json','actor-qualification.json'),(Path(__file__),'actor-qualification-source.py')]:
    ref=store(path,ctx['primary']);write_json_record(pub/(label+'.archive.json'),ref,output_root=pub)
rep=replicate_case(ctx,job);require(rep['all_destinations_verified'],'B512_actor_sources_not_two_copy')
write_json_record(work/'actor-qualification-retention.json',rep,output_root=work)
for folder in (repo/'Docs/StructTrain/DendrTimeLearner2',Path('C:/OneDrive/Science/AI/AIMI/Doktorat-DendrTimeLearner-2/2026-12-11-short25-b512-backfill-a1')):
    write_json_record(folder/'Short25B512ActorQualification-20261211-a1.json',proof,output_root=folder)
print(json.dumps(dict(resource_contracts=len(checks),Native_operations_submitted=0,both_copies=True)))
