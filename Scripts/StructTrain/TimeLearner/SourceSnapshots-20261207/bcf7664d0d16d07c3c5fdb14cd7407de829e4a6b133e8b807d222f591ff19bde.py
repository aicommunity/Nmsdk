from pathlib import Path
import ast,hashlib,json,os,sys
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T))
from tl_remote_api_20261130 import remote,control_dispatch
actor='/home/user/Nmsdk-experiments/operators/profile-science-7940aa3bbc24-exact-20261204'
script='''from pathlib import Path
import json,sys
sys.dont_write_bytecode=True;sys.path.insert(0,ACTOR)
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.recognition_metrics import load_physical_model_data_evaluation
from Scripts.StructTrain.TimeLearner.trial_response_timing import summarize_trial_timing
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations,coalesce_resource_requests
s=_source_snapshot(Path(ACTOR),'b2d52260cf6a5ca1f2065a961424c8129088e785')
print(json.dumps(dict(actor_source_accepted=True,source_snapshot=s)))
'''.replace('ACTOR',repr(actor))
r=remote('CNs-pair-reader-actor-preflight-20261205','4',script,timeout=55)
assert r['actor_source_accepted']
worker=T/'tl_CNs_original_pair_independent_worker_20261205.py';raw=worker.read_bytes();ast.parse(raw,feature_version=(3,10))
job='Worker4-CNs-On-original-pair-independent-20261205-r3';D=T/('tl-control-'+job);assert not D.exists();D.mkdir();(D/'worker.py').write_bytes(raw)
cats=json.loads((T/'tl-CNs-archive-catalogues-20261205.json').read_bytes())['catalogues'];sources=[]
for host,topology,members in [('12','Classic',8005),('17','Branch',7976)]:
 original=next(x for x in cats if x['path'].endswith('COn-Train-actual-Test-complete-primary-'+host+'-20261130-r2.json'))
 figures=next(x for x in cats if x['path'].endswith('COn-closed-figure-publication-'+host+'-20261130.json'))
 sources.append(dict(host=host,topology=topology,members=members,catalogue_relative_path='experiments/2026-11-30/'+Path(original['path']).name,catalogue_sha256=original['sha256'],figure_catalogue_relative_path='experiments/2026-11-30/'+Path(figures['path']).name,figure_catalogue_sha256=figures['sha256']))
q=dict(job_id=job,unit='tl-'+job,base='/home/user/Nmsdk-experiments',actor=actor,actor_commit='b2d52260cf6a5ca1f2065a961424c8129088e785',archive_root='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',sources=sources,output_catalogue_relative_path='experiments/2026-12-05/'+job+'.json',worker_sha256=hashlib.sha256(raw).hexdigest(),requirement='S-CNS: independent restore of both original full Train/Test bundles and 48 production observations; verify 304 archived figure members without Native replay; selected visual review remains separate.',expected_outcomes='both budget_exhausted/no completed boundary; baseline0TP0FP1FN7TN; confirmation and frozenTest1TP6FP0FN1TN each; no convergence or C-benefit claim',retained_restorations={'12':dict(directory='/home/user/Nmsdk-experiments/readbacks/Worker4-CNs-On-original-pair-independent-20261205-r1/restored-12',prior_job='Worker4-CNs-On-original-pair-independent-20261205-r1')},preserved_failure='r1 completed Classic8005 restoration, then exclusive progress JSON creation refused an overwrite. Unit authoritatively failed/MainPID0; no Native call. r2 uses unique immutable stage records and full exact SHA readback of retained8005 members.')
old=json.loads((T/'tl-CNs-closed-partial-reader-records-20261205.json').read_bytes())['records']
q['prior_attempts']=[dict(job_id=k,records=v,control_commit=sha)for (k,v),sha in zip(old.items(),['7808cee89115e122bc02dff1ff6f23719b666028','8868396867801d01c6383afe8780805ac310d74f'])]
q['completed_audit_credit']={'12':dict(reader_directory='/home/user/Nmsdk-experiments/readbacks/Worker4-CNs-On-original-pair-independent-20261205-r2',scope='Completed production Classic Train and all24 evaluation observation audits are reused only after every source8005 member and exact prior receipt bytes are reverified; no redundant numerical audit.',all_prior_receipt_identities_bound_in_request=True)}
q['preserved_failure']+=' r2 completed Classic Train+24 observation audits and restored all152 figures, then list-shaped partial summary was rejected by the dict-only generated JSON writer. Unit failed/MainPID0. r3 wraps the partial summary in an object; exact prior successful production audits and original sources are retained and verified. Both failed attempts and all3 control Git bundles are included in the final receipt archive.'
(D/'request.json').write_bytes((json.dumps(q,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
r=control_dispatch('4',q['base'],job,D,memory=10*1024**3,wall=5400,transport_timeout=55)
(T/('tl-'+job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8');print(json.dumps(r,indent=2))
