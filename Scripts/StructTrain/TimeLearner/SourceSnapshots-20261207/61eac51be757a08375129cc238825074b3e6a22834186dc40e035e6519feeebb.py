from pathlib import Path
import json,os,shutil,subprocess,sys,threading,time,traceback

sys.dont_write_bytecode=True;os.environ['PYTHONDONTWRITEBYTECODE']='1'
c=Path(__file__).resolve().parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);out.mkdir();sys.path.insert(0,q['actor'])
from Scripts.StructTrain.TimeLearner.external_archive import resolve,store
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot,_allocated_output_bytes
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
from Scripts.StructTrain.TimeLearner.prepared_report_inputs import load_report_inputs
from Scripts.StructTrain.TimeLearner.stopped_evidence import load_case
from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as digest

def load(p):return json.loads(p.read_bytes())
def write(p,v):
 with p.open('x',encoding='utf8',newline='\n')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
registry=lease=None;stop=threading.Event();thread=None;errors=[];restoration=None
try:
 write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
 actor=Path(q['actor']);before=_source_snapshot(actor,q['actor_commit']);nas=Path(q['archive_root']);os.environ['NMSDK_STRUCTTRAIN_ARCHIVE_ROOT']=str(nas)
 assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
 catalog_path=nas/q['source_catalog'];catalog=load(catalog_path);assert catalog['publication_status']=='staged_only_pending_complete_decoder_and_reader'
 assert catalog['members']==23702 and catalog['expanded_bytes']==13902908654
 assert shutil.disk_usage(out).free>=q['minimum_free_bytes']+q['maximum_output_bytes']
 registry=Reservations.open_existing(Path(q['registry']));lease=registry.reserve(q['job_id'],[dict(path=str(p),access=a)for p,a in[(actor,'read'),(c,'read'),(out,'write'),(Path(q['reuse_closed_reader']),'read')]],ttl_seconds=600,demands=dict(slots=1,memory_bytes=14*1024**3,disk_bytes=q['maximum_output_bytes']));write(out/'reservation.json',lease)
 def monitor():
  while not stop.wait(15):
   try:
    registry.heartbeat(lease['token'],ttl_seconds=600)
    assert shutil.disk_usage(out).free>=q['minimum_free_bytes']
    assert _allocated_output_bytes(out)<=q['maximum_output_bytes']
   except BaseException as e:
    errors.append(str(e));write(out/'resource-limit.json',dict(error=str(e),only_owned_job_stopped=True))
    own=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2];assert own.endswith('/'+q['unit']+'.service')
    subprocess.run(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',q['unit']+'.service'],check=True);return
 thread=threading.Thread(target=monitor,daemon=True);thread.start()
 stage=out/'staged';stage.mkdir();bundle_source=resolve(catalog['objects']['bundle.json'],nas);shutil.copyfile(bundle_source,stage/'bundle.json')
 assert file_record(stage/'bundle.json')['sha256']==catalog['objects']['bundle.json']['sha256']
 write(stage/'primary.tar.xz.archive.json',catalog['objects']['primary.tar.xz'])
 write(out/'source-catalog-binding.json',dict(catalog=file_record(catalog_path),objects=catalog['objects']))
 previous=Path(q['reuse_closed_reader']);state=subprocess.run(['systemctl','--user','show','timelearner-Classic-cap24-primary-independent-fr1395.service','-p','LoadState','-p','MainPID','-p','ControlGroup'],capture_output=True,text=True,check=True);s=dict(v.split('=',1)for v in state.stdout.splitlines()if'='in v)
 assert s.get('LoadState')=='not-found'or s.get('MainPID')=='0'and not s.get('ControlGroup')
 assert load(previous/'failure.json')['all_member_decoder_completed']is True
 resolve(catalog['objects']['primary.tar.xz'],nas)
 canonical=previous/'canonical';declared=load(stage/'bundle.json')['members'];actual={p.relative_to(canonical).as_posix()for p in canonical.rglob('*')if p.is_file()}
 assert actual==set(declared)
 for name,row in declared.items():
  p=canonical/name;assert not p.is_symlink();r=file_record(p);assert(r['size'],r['sha256'])==(row['bytes'],row['sha256'])
 restoration=load(previous/'all-members-decoded.json');assert restoration['archive_sha256']==catalog['objects']['primary.tar.xz']['sha256']
 write(out/'closed-restoration-readback.json',dict(previous_decoder=file_record(previous/'all-members-decoded.json'),all23702_cached_member_bytes_rehashed=True,compressed_archive_sha256_reverified=True,no_reextraction=True))
 assert restoration['archive_members_verified']==restoration['retained_regular_files']==23702 and not restoration['omitted_redundant_aliases']
 assert not errors;write(out/'all-members-decoded.json',restoration);canonical=previous/'canonical';git_proof={}
 for label,row in catalog['frozen_control_Git'].items():
  repository=out/'verified-control-Git'/label;repository.mkdir(parents=True);bundle=canonical/'publisher/control-Git-bundles'/(label+'.bundle')
  for args in [['init','--quiet'],['config','gc.auto','0'],['config','maintenance.auto','false'],['bundle','verify',str(bundle)],['bundle','unbundle',str(bundle)],['fsck','--no-reflogs']]:
   r=subprocess.run(['git','-C',str(repository),*args],capture_output=True,timeout=120);assert r.returncode==0,r.stderr.decode(errors='replace')[-1500:]
  names=subprocess.check_output(['git','-C',str(repository),'ls-tree','-r','--name-only',row['commit']]).decode().splitlines();assert len(names)==row['files']
  for name in names:
   assert subprocess.check_output(['git','-C',str(repository),'show',row['commit']+':'+name])==(canonical/'control-Git-files'/label/name).read_bytes()
  git_proof[label]=dict(commit=row['commit'],files=len(names),all_blobs_equal=True,bundle=file_record(bundle))
 write(out/'control-Git-readback.json',git_proof)
 bundle=load(stage/'bundle.json');loaded=load(canonical/'publisher/all-owned-loaded-files.json')
 archived={r['sha256']:r['bytes']for name,r in bundle['members'].items()if name.startswith('actual-loaded-bytes/')}
 for role,rows in loaded.items():
  assert len(rows)==catalog['actual_loaded_file_counts'][role]
  assert all(archived.get(r['sha256'])==r['size']for r in rows)
 write(out/'loaded-byte-bindings.json',dict(role_counts={k:len(v)for k,v in loaded.items()},all_declared_loaded_bytes_bound_to_decoded_members=True,native_execution_attested_by_this_reader=False))
 results={}
 for label,wanted in [('baseline',dict(TP=0,FP=0,FN=1,TN=7)),('candidate',dict(TP=1,FP=1,FN=0,TN=6))]:
  native=canonical/label/'native-run/native';binding=load_report_inputs(canonical/label/'orchestration/independent-audit.json',native_directory=native)
  inputs=canonical/label/'inputs';envelope=load(inputs/'native-job-source.json');source_case=load_case(inputs/envelope['source']['path']);job={**envelope['job'],'source_stopped':source_case[0]}
  assert job['sha256']==binding['audit']['resolved_job_sha256']==digest({k:v for k,v in job.items()if k!='sha256'})
  audited=audit_execution('diagnostic-evaluate',native,job,source_case)
  counts=audited['metrics']['pooled_counts'];assert audited['frozen_model_verified'] and audited['metrics']['validity']=='valid'
  assert {k:counts[k]for k in wanted}==wanted and counts==binding['metrics']['pooled_counts']
  write(out/(label+'-independent-native-audit.json'),audited)
  results[label]=dict(counts=counts,model_revision=audited['metrics']['model_revision'],complete_source_history_reaudited=True,all_eight_native_windows_and_spikes_reaudited=True,frozen_model_verified=True,threshold=audited['metrics']['effective_threshold'])
  assert not errors
 assert _source_snapshot(actor,q['actor_commit'])==before;write(out/'source-after.json',before)
 report=dict(kind='timelearner_cap24_compact_primary_independent_readback',schema_version=1,restoration=restoration,source_catalog=file_record(catalog_path),control_Git=git_proof,results=results,all_member_bytes_decoded=True,all_declared_loaded_bytes_bound_to_decoded_members=True,complete_source_history_reaudited=True,manual_visual_acceptance=False,new_native_model_execution=False,training_convergence_claim=False,original_symbolic_link_target_attested=False,full_original_Train_outer_campaign_closure_complete=False,scientific_verdict=None)
 write(out/'independent-readback.json',report)
 target=nas/q['catalog'];assert not target.exists();target.parent.mkdir(parents=True,exist_ok=True);write(target,dict(**report,reader_report=store(out/'independent-readback.json',nas)))
 write(out/'terminal.json',dict(execution='completed',validity='valid',archive_members_verified=23702,all_16_windows_reaudited=True,source_history_reaudited=True,counts={k:v['counts']for k,v in results.items()},catalog_path=str(target),catalog=store(target,nas),manual_visual_acceptance=False,new_Train=False,scientific_verdict=None))
except BaseException as e:write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc(),all_member_decoder_completed=restoration is not None,scientific_verdict=None));raise
finally:
 stop.set()
 if thread is not None:thread.join(timeout=20)
 if lease is not None:registry.release(lease['token'],note='Independent Python reader finished; no native model was launched')
