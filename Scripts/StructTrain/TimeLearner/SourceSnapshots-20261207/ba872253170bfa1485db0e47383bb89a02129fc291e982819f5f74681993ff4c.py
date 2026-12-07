from pathlib import Path
import hashlib,importlib.util,json,sys,traceback
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-candidate-cap-tools-win-dp6';sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle,restore_native_bundle
p=b/'controls/windows-process-lifetime-ab-dn16/candidate.py';assert file_record(p)['sha256']=='d7cda6a2a1a1387858777a50197b2cf38946741e202466aaf16957c9d52b7476';name='Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study';s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
api,k=_kernel();load=lambda p:json.loads(p.read_bytes())
try:
 c=b/'controls/Classic-candidate-cap-pair-dp17';tests=load(c/'tests-result.json');assert tests['successful']and tests['run']==tests['tests']==26 and not tests['skipped']
 assert load(c/'tests-process-result.json')['all_processes_closed']and all(not live(api,k,load(p))for p in (c/'tests-process').rglob('owned-process.json'))
 job=b/'jobs/classic-n0-length4-cap8-dp17';assert load(job/'preflight-accepted.json')['effective_initial_model_checked']and load(job/'cold-start-comparison.json')['physical_graph_and_parameters_preserved']
 for phase in ['preflight','factor-preflight','cli-process']:
  assert all(not live(api,k,load(p))for p in (job/phase).rglob('owned-process.json'))
 files={}
 def addtree(root,prefix):
  for p in root.rglob('*'):
   if '.git'in p.relative_to(root).parts:continue
   assert not p.is_symlink()and not p.is_junction()
   if p.is_file():files[prefix+'/'+p.relative_to(root).as_posix()]=p
 for n in ['worker.py','tests.py','audit.py','request.json','protocol.json','controls.bundle','declared-controls.bundle','conditions.json','declared-cases.json','source-snapshot.json','tests-result.json','tests-process-result.json','tests.log','analysis-runtime.json']:
  p=c/n;assert p.is_file();files['producer/'+n]=p
 addtree(c/'artifacts','producer/artifacts');addtree(c/'tests-process','producer/tests-process');addtree(c/'two-sweep-fixture','producer/two-sweep-fixture')
 for cap in [8,24]:
  root=b/'controls'/('classic-n0-length4-cap'+str(cap)+'-dp17')
  for n in ['job.json','factor-job.json','runtime.json','specification.json']:files['cases/'+str(cap)+'/'+n]=root/n
  addtree(root/'input','cases/'+str(cap)+'/input')
 for phase in ['preflight','factor-preflight','cli-process']:addtree(job/phase,'cap8-preflight/'+phase)
 for n in ['preflight-accepted.json','cold-start-comparison.json','cli.json']:files['cap8-preflight/'+n]=job/n
 for n in ['Classic-candidate-cap-pair-dp11','Classic-candidate-cap-pair-dp13']:
  root=b/'controls'/n;assert not live(api,k,load(root/'owner.json'))and(root/'exception.json').is_file();addtree(root,'failed-preparations/'+n)
 for n in ['tools.bundle','tools-v2.bundle']:files['source-delivery/'+n]=b/'incoming-candidate-cap-dp6'/n
 expanded=sum(p.stat().st_size for p in files.values());assert expanded<128*1024**2
 out=b/'controls/Classic-cap-pair-preparation-archive-dp20';assert not out.exists();out.mkdir();bundle=create_native_bundle(files,out/'package',dictionary_bytes=8*1024**2,deduplicate_content=True);restored=restore_native_bundle(out/'package/bundle.json',out/'restored')
 result=dict(kind='timelearner_Classic_cap_pair_preparation_primary_archive',schema_version=1,primary=file_record(out/'package/primary.tar.xz'),bundle=file_record(out/'package/bundle.json'),restoration=restored,members=len(files),expanded_bytes=expanded,tool_root='177cc36df02caf33af859852bc7ef4e14fb7ddea',native_sdk_root='891a75b39b2b020025aedc7e6158f89fd2f25ed2',tests=dict(run=26,successful=True,skipped=0),cap8_cold_graph=load(job/'cold-start-comparison.json'),cap8_positive_control=load(job/'preflight-accepted.json'),conditions=load(c/'conditions.json'),whole_Train_primary_not_included=True,scientific_result_not_yet_known=True,prior_preparation_failures_preserved=True,training_process_not_stopped_or_modified=True,scientific_verdict=None)
 (out/'terminal.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());print(json.dumps(result))
except BaseException as e:print(json.dumps(dict(operation_error=str(e),traceback=traceback.format_exc())))
