"""One declared B512 packet and metadata qualification; no Native launch."""
import sys,json,hashlib,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
home=Path('C:/Users/User/.codex/worktrees/dendr-timelearner2');repo=home/'nmsdk'
sys.path.insert(0,str(repo))
from Scripts.StructTrain.TimeLearner.native_evidence import load,require
from Scripts.StructTrain.TimeLearner.dendr_study import contexts
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.dendr_case_replication import replicate_case
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.dendr_resource_admission import build_admission
from Scripts.StructTrain.TimeLearner import dendr_short_condition_bridge as bridge
from Scripts.StructTrain.TimeLearner.dendr_condition_requests import load_matrix,concrete_job,PREFIX
frozen=home/'management/matrix-manager-20261211-a5';ctx=contexts(load(frozen/'storage.json'))
root=ctx['primary'].checked();sdk=frozen/'datasdk';work=home/'management/short25-b512-backfill-20261211-a1';work.mkdir(exist_ok=True)
require(not (work/'preparation.json').exists() and not (work/'prepared.json').exists(),'B512_preparation_already_finalized')
rows={c['id']:c for c in load_matrix(sdk)};require(len(rows)==640,'B512_full_matrix_required')
mass_ref=load(root/'runs/study-control/mass-resource-admission.json.archive.json')
mass=load(resolve(mass_ref,ctx['primary']));require(build_admission(mass['pilot_terminals'],ctx['primary'])==mass,
    'B512_eight_real_profile_admission_not_current')
old=load(repo/'Docs/StructTrain/DendrTimeLearner2/Short25ConditionPrepared-20261210.json')['resource_admission']
a=bridge.admission(ctx['primary'],old['source_pilot'],rows[bridge.CONDITION])
b=bridge.admission(ctx['primary'],old['source_pilot'],rows[bridge.BACKFILL_CONDITION])
require(a==old,'B512_legacy_B128_resource_values_changed')
aa=dict(a);bb=dict(b);aa.pop('condition_id');bb.pop('condition_id');require(aa==bb,'B512_resource_caps_changed')
src=root/'incoming/resource-pilot-classic-ns-c1000pf-f2000-20261207-a1'
corpus=load(sdk/PREFIX/'measured-corpus-v1/span25-f2000.json');kernel=load(src/'kernel.json');archive=load(src/'receiver-archive.json')
jobs=[concrete_job(rows[i],corpus,kernel,archive,'backfill-budget-comparison') for i in (bridge.CONDITION,bridge.BACKFILL_CONDITION)]
def diff(a,b,p=''):
    if type(a)!=type(b):return [(p,a,b)]
    if isinstance(a,dict):
        out=[]
        for k in sorted(set(a)|set(b)):out+=diff(a.get(k),b.get(k),p+'.'+k)
        return out
    if isinstance(a,list):
        if len(a)!=len(b):return [(p,a,b)]
        return sum((diff(x,y,p+'['+str(n)+']') for n,(x,y) in enumerate(zip(a,b))),[])
    return [] if a==b else [(p,a,b)]
differences=[list(row) for row in diff(*jobs)]
allowed={'.configuration.composite_measurement.attempt_limits.maximum_groups',
    '.configuration.composite_measurement.attempt_limits.maximum_native_probes',
    '.configuration.composite_measurement.attempt_limits.maximum_total_samples',
    '.configuration.maximum_model_seconds','.configuration.search.maximum_candidates_per_input',
    '.configuration.search.maximum_edits','.configuration.search.maximum_probes',
    '.configuration.search.maximum_sweeps','.maximum_model_ticks','.sha256'}
require({r[0] for r in differences}==allowed,'B512_physics_or_protocol_changed')
for path,x,y in differences:
    if path!='.sha256':require(type(x) in (int,float) and type(y) in (int,float) and y>x,'B512_budget_not_increasing')
prepared=bridge.stage(sdk,ctx['primary'],'backfill-20261211-a1',condition_id=bridge.BACKFILL_CONDITION)
require(prepared['status']=='prepared_not_launched','B512_existing_attempt_must_be_preserved')
job=prepared['job_id'];incoming=root/'incoming'/job;pub=root/'runs'/job;pub.mkdir(exist_ok=True)
q=load(incoming/'request.json')
require(q['short_bridge_admission']==b and q['schema_version']==3 and q['worker_host']=='Worker4','B512_packet_profile_changed')
require(hashlib.sha256((incoming/'request.json').read_bytes()).hexdigest()==prepared['request_sha256'],
    'B512_prepared_request_changed')
for name,digest in {**q['files'],'dendr_training_condition.py':q['worker_sha256']}.items():
    require(hashlib.sha256((incoming/name).read_bytes()).hexdigest()==digest,'B512_packet_file_changed')
proof=dict(kind='dendr_timelearner2_short25_B512_backfill_preparation',schema_version=1,
    condition_id=bridge.BACKFILL_CONDITION,job_id=job,request_sha256=prepared['request_sha256'],
    native_job_sha256=prepared['native_job_sha256'],matrix_conditions=640,mass_eight_profile_admission=mass_ref,
    legacy_B128_resource_values_preserved=True,B512_resource_admission=b,
    same_run_id_job_differences=differences,only_declared_budget_fields_and_document_hash_differ=True,
    scientific_operations_submitted=0,model_launch_requires_published_code_and_fresh_positive_resources=True,
    scientific_intent_created=False,generic_Worker4_Train_admission=False,technical_repeat=False,goal_complete=False)
for path,value in [(work/'preparation.json',proof),(work/'prepared.json',prepared)]:
    write_json_record(path,value,output_root=work)
for path,label in [(work/'preparation.json','B512-preparation'),(incoming/'request.json','prepared-request'),
    (Path(__file__),'preparation-source'),
    (work/'preparation-source-before-tuple-normalization.py','preparation-source-initial'),
    (work/'preparation-initial-failure.json','preparation-initial-failure'),
    (repo/'Docs/StructTrain/DendrTimeLearner2/Short25B512BackfillDeclaration-20261211.ru.md','declaration')]:
    ref=store(path,ctx['primary']);write_json_record(pub/(label+'.json.archive.json'),ref,output_root=pub)
rep=replicate_case(ctx,job);require(rep['all_destinations_verified'],'B512_packet_and_proof_not_two_copy')
write_json_record(work/'preparation-retention.json',rep,output_root=work)
doc=repo/'Docs/StructTrain/DendrTimeLearner2';out=Path('C:/OneDrive/Science/AI/AIMI/Doktorat-DendrTimeLearner-2/2026-12-11-short25-b512-backfill-a1');out.mkdir()
for folder in (doc,out):write_json_record(folder/'Short25B512BackfillPreparation-20261211-a1.json',proof,output_root=folder)
with (out/'Short25B512BackfillDeclaration-20261211.ru.md').open('xb') as f:f.write((doc/'Short25B512BackfillDeclaration-20261211.ru.md').read_bytes())
print(json.dumps(dict(prepared=job,request_sha256=prepared['request_sha256'],budget_difference_paths=10,
    Native_operations_submitted=0,both_copies=True,old_profile_unchanged=True)),flush=True)
